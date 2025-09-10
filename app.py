import time
import threading
import yaml
from prometheus_client import start_http_server, Gauge, Counter, Histogram
import logging
import os
import importlib

# 自监控指标
COLLECTOR_UP = Gauge(
    'exporter_collector_up',
    'Whether the collector is up and running',
    ['collector', 'account']
)

COLLECTOR_SCRAPE_DURATION = Histogram(
    'exporter_collector_scrape_duration_seconds',
    'Duration of collector scrapes',
    ['collector', 'account']
)

SCRAPE_ERRORS_TOTAL = Counter(
    'exporter_scrape_errors_total',
    'Total number of scrape errors',
    ['collector', 'account', 'error_type']
)


def setup_logging(log_level):
    """
    设置日志级别
    
    :param log_level: 日志级别字符串
    """
    # 将字符串级别的日志转换为logging模块的常量
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    # 配置日志
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def main(config_path='config/config.yaml'):
    """
    主函数
    
    :param config_path: 配置文件路径
    """
    exporter = CloudExporter(config_path)
    exporter.start()


class CloudExporter:
    """
    云服务Exporter主程序
    """
    
    def __init__(self, config_path='config/config.yaml'):
        """
        初始化Exporter
        
        :param config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        
        # 设置日志级别
        log_level = self.config.get('exporter', {}).get('log_level', 'INFO')
        setup_logging(log_level)
        
        self.logger = logging.getLogger(__name__)
        self.collectors = []
        self.threads = []
        
    def _load_config(self, config_path):
        """
        加载配置文件
        
        :param config_path: 配置文件路径
        :return: 配置对象
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
            
    def _setup_collectors(self):
        """
        设置指标收集器
        """
        # 修复配置键名问题
        accounts = self.config.get('tencent_cloud_accounts', [])  
        for account in accounts:
            account_name = account['name']
            self.logger.info(f"Setting up collectors for account: {account_name}")
            
            # 根据启用的模块动态创建收集器
            for module_name, module_config in account['modules'].items():
                if module_config.get('enabled', False):
                    try:
                        # 动态导入对应的收集器类
                        module = importlib.import_module(f'collectors.{module_name}_metrics')
                        # 修复类名转换逻辑，直接转换为全大写
                        class_name = module_name.upper() + 'Collector'
                        collector_class = getattr(module, class_name)
                        
                        # 创建收集器实例
                        collector = collector_class(account_name, account, module_config)
                        self.collectors.append(collector)
                        self.logger.info(f"Successfully created {module_name} collector for account: {account_name}")
                        
                        # 初始化自监控指标
                        COLLECTOR_UP.labels(collector=module_name, account=account_name).set(1)
                    except (ImportError, AttributeError) as e:
                        self.logger.error(f"Failed to create {module_name} collector for account {account_name}: {e}")
                        SCRAPE_ERRORS_TOTAL.labels(
                            collector=module_name, 
                            account=account_name, 
                            error_type='import_error'
                        ).inc()
                    except Exception as e:
                        self.logger.error(f"Unexpected error creating {module_name} collector for account {account_name}: {e}")
                        SCRAPE_ERRORS_TOTAL.labels(
                            collector=module_name, 
                            account=account_name, 
                            error_type='unexpected_error'
                        ).inc()
            
    def _collect_metrics(self):
        """
        收集所有指标
        """
        while True:
            try:
                # 记录开始时间
                start_time = time.time()
                
                # 执行所有收集器的collect方法
                for collector in self.collectors:
                    # 修复模块名提取逻辑
                    class_name = collector.__class__.__name__
                    # 从配置中获取原始的模块名，而不是通过类名推断
                    module_name = None
                    for account in self.config.get('tencent_cloud_accounts', []):
                        if account['name'] == collector.name:
                            for mod_name, mod_config in account['modules'].items():
                                expected_class_name = mod_name.upper() + 'Collector'
                                if class_name == expected_class_name:
                                    module_name = mod_name
                                    break
                            if module_name:
                                break
                    
                    # 如果没有找到匹配的模块名，使用类名推断方法作为备选
                    if not module_name:
                        module_name = class_name.replace('Collector', '').lower()
                    
                    account_name = collector.name
                    
                    try:
                        with COLLECTOR_SCRAPE_DURATION.labels(collector=module_name, account=account_name).time():
                            collector.collect()
                        # 收集成功，设置状态为1
                        COLLECTOR_UP.labels(collector=module_name, account=account_name).set(1)
                    except Exception as e:
                        self.logger.error(f"Error collecting metrics from {module_name} for account {account_name}: {e}")
                        # 收集失败，设置状态为0
                        COLLECTOR_UP.labels(collector=module_name, account=account_name).set(0)
                        SCRAPE_ERRORS_TOTAL.labels(
                            collector=module_name, 
                            account=account_name, 
                            error_type='collection_error'
                        ).inc()
                
                # 计算执行时间
                execution_time = time.time() - start_time
                
                # 获取所有收集器中最小的collection_interval值作为采集间隔
                if self.collectors:
                    min_interval = min(collector.collection_interval for collector in self.collectors)
                    # 确保睡眠时间不为负数
                    sleep_time = max(min_interval - execution_time, 0)
                    self.logger.debug(f"Metrics collection took {execution_time:.2f} seconds, sleeping for {sleep_time:.2f} seconds")
                    time.sleep(sleep_time)
                else:
                    # 如果没有收集器，使用默认间隔
                    time.sleep(60)
            except Exception as e:
                self.logger.error(f"Error collecting metrics: {e}")
                # 出现错误时等待一段时间再重试
                time.sleep(60)
                
    def start(self):
        """
        启动Exporter
        """
        # 设置收集器
        self._setup_collectors()
        
        # 启动指标收集线程
        collect_thread = threading.Thread(target=self._collect_metrics, daemon=True)
        collect_thread.start()
        self.threads.append(collect_thread)
        
        # 启动Prometheus HTTP服务器
        port = self.config['exporter'].get('port', 9091)
        address = self.config['exporter'].get('address', '0.0.0.0')
        
        self.logger.info(f"Starting Prometheus exporter on {address}:{port}")
        start_http_server(port, addr=address)
        
        # 保持程序运行
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Shutting down exporter...")
            # 清理资源
            for thread in self.threads:
                if thread.is_alive():
                    thread.join(timeout=5)


if __name__ == '__main__':
    main()