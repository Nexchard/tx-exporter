from collectors.base_collector import BaseCollector, rate_limited_api_call
from prometheus_client import Gauge
import logging
import datetime

# 腾讯云SDK导入
try:
    from tencentcloud.common import credential
    from tencentcloud.common.profile.client_profile import ClientProfile
    from tencentcloud.common.profile.http_profile import HttpProfile
    from tencentcloud.cvm.v20170312 import cvm_client, models
    SDK_AVAILABLE = True
except ImportError:
    # 如果SDK不可用，则设置标志位
    SDK_AVAILABLE = False
    credential = None
    ClientProfile = None
    HttpProfile = None
    cvm_client = None
    models = None

logger = logging.getLogger(__name__)

# 定义模块级指标，避免重复注册
# CVM实例总数指标
CVM_INSTANCES_TOTAL = Gauge(
    'tencentcloud_cvm_instances_total',
    'Total number of CVM instances',
    ['account', 'region']
)

# CVM实例状态指标
CVM_INSTANCE_STATE = Gauge(
    'tencentcloud_cvm_instance_state',
    'State of CVM instances (0: stopped, 1: running, 2: creating, 3: terminating, 4: isolated)',
    ['account', 'region', 'instance_id', 'instance_name']
)

# CVM实例计费模式指标
CVM_INSTANCE_CHARGE_TYPE = Gauge(
    'tencentcloud_cvm_instance_charge_type',
    'Charge type of CVM instances (0: unknown, 1: prepaid, 2: postpaid_by_hour, 3: cdh_paid)',
    ['account', 'region', 'instance_id', 'instance_name']
)

# CVM实例到期时间指标
CVM_INSTANCE_EXPIRED_TIME = Gauge(
    'tencentcloud_cvm_instance_expired_time',
    'Expired time of CVM instances (Unix timestamp)',
    ['account', 'region', 'instance_id', 'instance_name']
)


class DESCRIBEINSTANCESCollector(BaseCollector):
    """
    腾讯云CVM实例指标收集器
    对应SDK中DescribeInstances接口
    """

    def __init__(self, name, account_config, module_config=None):
        super().__init__(name, account_config, module_config)
        
        # 检查SDK是否可用
        if not SDK_AVAILABLE:
            logger.error("Tencent Cloud SDK is not available. Please install the required SDK packages.")
            self.client = None
            return
        
        # 检查必需的认证信息
        if not self.ak or not self.sk:
            logger.error(f"Missing SecretId/SecretKey credentials for DESCRIBEINSTANCES collector in account {self.name}")
            self.client = None
            return
            
        # 获取region参数，支持单region或多region配置
        if 'regions' in self.module_config:
            self.regions = self.module_config.get('regions', [])
        elif 'region' in self.module_config:
            self.regions = [self.module_config.get('region')]
        else:
            # 默认region
            self.regions = [account_config.get('auth', {}).get('region', 'ap-guangzhou')]
            
        # 初始化认证信息
        try:
            # 实例化认证对象
            self.cred = credential.Credential(self.ak, self.sk)
            
            # 实例化HTTP选项
            self.httpProfile = HttpProfile()
            self.httpProfile.endpoint = "cvm.tencentcloudapi.com"
            
            # 实例化客户端选项
            self.clientProfile = ClientProfile()
            self.clientProfile.httpProfile = self.httpProfile
        except Exception as e:
            logger.error(f"Failed to initialize Tencent Cloud SDK for account {self.name}: {e}")
            self.client = None

    def collect(self):
        """
        收集CVM实例指标
        """
        if not self.ak or not self.sk:
            logger.warning(f"Missing SecretId/SecretKey credentials for DESCRIBEINSTANCES collector in account {self.name}")
            return
            
        # 检查regions是否已正确设置
        if not hasattr(self, 'regions'):
            logger.error(f"Regions not properly initialized for DESCRIBEINSTANCES collector in account {self.name}")
            return
            
        try:
            from tencentcloud.cvm.v20170312 import models
            
            # 为每个region收集数据
            for region in self.regions:
                # 为当前region实例化client对象
                client = cvm_client.CvmClient(self.cred, region, self.clientProfile)
                
                # 实例化请求对象
                req = models.DescribeInstancesRequest()
                params = {}
                req.from_json_string("{}")
                
                # 控制API请求频率
                rate_limited_api_call()

                # 发起请求
                resp = client.DescribeInstances(req)
                
                # 解析响应数据并更新指标
                # 设置实例总数
                CVM_INSTANCES_TOTAL.labels(account=self.name, region=region).set(resp.TotalCount or 0)
                
                # 处理每个实例的详细信息
                if resp.InstanceSet:
                    for instance in resp.InstanceSet:
                        instance_id = instance.InstanceId or 'unknown'
                        instance_name = instance.InstanceName or 'unnamed'
                        
                        # 设置实例状态指标
                        state_value = self._get_instance_state_value(instance.InstanceState)
                        CVM_INSTANCE_STATE.labels(
                            account=self.name, 
                            region=region, 
                            instance_id=instance_id, 
                            instance_name=instance_name
                        ).set(state_value)
                        
                        # 设置实例计费模式指标
                        charge_type_value = self._get_instance_charge_type_value(instance.InstanceChargeType)
                        CVM_INSTANCE_CHARGE_TYPE.labels(
                            account=self.name, 
                            region=region, 
                            instance_id=instance_id, 
                            instance_name=instance_name
                        ).set(charge_type_value)
                        
                        # 设置实例到期时间指标
                        expired_time = self._parse_time_to_timestamp(instance.ExpiredTime)
                        CVM_INSTANCE_EXPIRED_TIME.labels(
                            account=self.name, 
                            region=region, 
                            instance_id=instance_id, 
                            instance_name=instance_name
                        ).set(expired_time)
                
        except Exception as e:
            logger.error(f"Error collecting DESCRIBEINSTANCES metrics for account {self.name}: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
    def _get_instance_state_value(self, state):
        """
        将实例状态字符串转换为数值
        """
        state_map = {
            'PENDING': 2,        # 创建中
            'LAUNCH_FAILED': 2,  # 创建失败
            'RUNNING': 1,        # 运行中
            'STOPPED': 0,        # 已停止
            'STARTING': 2,       # 启动中
            'STOPPING': 2,       # 停止中
            'REBOOTING': 2,      # 重启中
            'SHUTDOWN': 3,       # 关机中
            'TERMINATING': 3,    # 销毁中
            'ISOLATING': 4,      # 隔离中
            'ISOLATED': 4        # 已隔离
        }
        return state_map.get(state.upper(), 0) if state else 0
        
    def _get_instance_charge_type_value(self, charge_type):
        """
        将实例计费模式字符串转换为数值
        """
        charge_type_map = {
            'PREPAID': 1,           # 包年包月
            'POSTPAID_BY_HOUR': 2,  # 按量计费
            'CDHPAID': 3            # CDH付费
        }
        return charge_type_map.get(charge_type.upper(), 0) if charge_type else 0
        
    def _parse_time_to_timestamp(self, time_str):
        """
        将ISO时间字符串转换为Unix时间戳
        """
        if not time_str:
            return 0
            
        try:
            # 解析类似 "2026-01-03T05:39:29Z" 的时间格式
            dt = datetime.datetime.strptime(time_str, "%Y-%m-%dT%H:%M:%SZ")
            return int(dt.timestamp())
        except Exception as e:
            logger.warning(f"Failed to parse time string {time_str}: {e}")
            return 0
            
    def describe(self):
        """
        描述此收集器提供的指标
        """
        return [
            CVM_INSTANCES_TOTAL,
            CVM_INSTANCE_STATE,
            CVM_INSTANCE_CHARGE_TYPE,
            CVM_INSTANCE_EXPIRED_TIME
        ]