from abc import ABC, abstractmethod
from prometheus_client import CollectorRegistry
import re
import logging
import time
import threading

logger = logging.getLogger(__name__)

# 全局请求频率控制
API_REQUEST_INTERVAL = 1.0 / 15.0  # 15次每秒
_last_api_request_time = 0
_api_request_lock = threading.Lock()


def rate_limited_api_call():
    """
    控制API请求频率的函数
    """
    global _last_api_request_time
    with _api_request_lock:
        current_time = time.time()
        time_since_last_call = current_time - _last_api_request_time
        
        if time_since_last_call < API_REQUEST_INTERVAL:
            sleep_time = API_REQUEST_INTERVAL - time_since_last_call
            time.sleep(sleep_time)
        
        _last_api_request_time = time.time()


class BaseCollector(ABC):
    """
    采集器基类，所有具体的云服务采集器都应该继承此类
    """

    def __init__(self, name, account_config, module_config=None):
        """
        初始化采集器
        
        :param name: 采集器名称
        :param account_config: 账号配置信息
        :param module_config: 模块配置信息
        """
        self.name = name
        self.account_config = account_config
        self.module_config = module_config or {}
        
        # 认证信息 - 优先使用模块配置，否则使用账号配置
        self.ak = self.module_config.get('ak') or account_config['auth'].get('ak')
        self.sk = self.module_config.get('sk') or account_config['auth'].get('sk')
        
        # 认证方式
        self.auth_type = self.module_config.get('auth_type', 'aksk')  # 默认使用AK/SK认证
        
        # 项目和区域信息 - 优先使用模块配置，否则使用账号配置
        self.project_id = self.module_config.get('project_id') or account_config.get('auth', {}).get('project_id')
        self.region = self.module_config.get('region') or account_config.get('auth', {}).get('region')
        
        # API参数
        self.params = self.module_config.get('params', {})
        self.collection_interval = self._parse_time_interval(self.module_config.get('collection_interval', 60))
        
    def _parse_time_interval(self, interval):
        """
        解析时间间隔配置，支持多种单位
        
        :param interval: 时间间隔配置，可以是数字（秒）或字符串（带单位）
        :return: 以秒为单位的时间间隔
        """
        if isinstance(interval, (int, float)):
            # 如果是数字，直接作为秒数返回
            return interval
        elif isinstance(interval, str):
            # 如果是字符串，解析单位
            match = re.match(r'^(\d+(?:\.\d+)?)\s*([a-zA-Z]+)$', interval.strip())
            if match:
                value = float(match.group(1))
                unit = match.group(2).lower()
                
                if unit in ['s', 'sec', 'second', 'seconds']:
                    return value
                elif unit in ['m', 'min', 'minute', 'minutes']:
                    return value * 60
                elif unit in ['h', 'hr', 'hour', 'hours']:
                    return value * 3600
                elif unit in ['d', 'day', 'days']:
                    return value * 86400
                else:
                    # 未知单位，默认作为秒处理
                    return value
            else:
                # 没有单位的字符串，尝试转换为数字
                try:
                    return float(interval)
                except ValueError:
                    # 转换失败，返回默认值
                    return 60
        else:
            # 其他类型，返回默认值
            return 60
        
    @abstractmethod
    def collect(self):
        """
        抽象方法，用于收集指标数据
        子类必须实现此方法
        """
        pass
        
    @abstractmethod
    def describe(self):
        """
        抽象方法，描述此收集器提供的指标
        子类必须实现此方法
        """
        pass