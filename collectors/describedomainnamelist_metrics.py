from collectors.base_collector import BaseCollector, rate_limited_api_call
from prometheus_client import Gauge
import logging
import datetime

# 腾讯云SDK导入
try:
    from tencentcloud.common import credential
    from tencentcloud.common.profile.client_profile import ClientProfile
    from tencentcloud.common.profile.http_profile import HttpProfile
    from tencentcloud.domain.v20180808 import domain_client, models
    SDK_AVAILABLE = True
except ImportError:
    # 如果SDK不可用，则设置标志位
    SDK_AVAILABLE = False
    credential = None
    ClientProfile = None
    HttpProfile = None
    domain_client = None
    models = None

logger = logging.getLogger(__name__)

# 定义模块级指标，避免重复注册
# 域名总数指标
DOMAIN_TOTAL_COUNT = Gauge(
    'tencentcloud_domain_total_count',
    'Total number of domains',
    ['account']
)

# 域名信息指标
DOMAIN_INFO = Gauge(
    'tencentcloud_domain_info',
    'Domain information with expiration status',
    ['account', 'domain_id', 'domain_name', 'tld']
)

# 域名到期时间指标
DOMAIN_EXPIRATION_TIME = Gauge(
    'tencentcloud_domain_expiration_time',
    'Domain expiration time (Unix timestamp)',
    ['account', 'domain_id', 'domain_name']
)


class DESCRIBEDOMAINNAMELISTCollector(BaseCollector):
    """
    腾讯云域名列表指标收集器
    对应SDK中DescribeDomainNameList接口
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
            logger.error(f"Missing SecretId/SecretKey credentials for DESCRIBEDOMAINNAMELIST collector in account {self.name}")
            self.client = None
            return
            
        try:
            # 初始化腾讯云SDK相关配置
            # 实例化认证对象
            cred = credential.Credential(self.ak, self.sk)

            # 实例化HTTP选项
            httpProfile = HttpProfile()
            httpProfile.endpoint = "domain.tencentcloudapi.com"

            # 实例化客户端选项
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            
            # 实例化请求产品的client对象，此接口不需要region参数
            self.client = domain_client.DomainClient(cred, "", clientProfile)
            
        except Exception as e:
            logger.error(f"Failed to initialize Tencent Cloud SDK for account {self.name}: {e}")
            self.client = None

    def collect(self):
        """
        收集域名列表指标
        """
        if not self.client:
            logger.warning(f"Tencent Cloud SDK client not initialized for DESCRIBEDOMAINNAMELIST collector in account {self.name}")
            return
            
        try:
            from tencentcloud.domain.v20180808 import models
            
            # 实例化请求对象
            req = models.DescribeDomainNameListRequest()
            params = {}
            req.from_json_string("{}")
            
            # 控制API请求频率
            rate_limited_api_call()

            # 发起请求
            resp = self.client.DescribeDomainNameList(req)
            
            # 解析响应数据并更新指标
            # 设置域名总数
            DOMAIN_TOTAL_COUNT.labels(account=self.name).set(resp.TotalCount or 0)
            
            # 处理每个域名的详细信息
            if resp.DomainSet:
                for domain in resp.DomainSet:
                    domain_id = domain.DomainId or 'unknown'
                    domain_name = domain.DomainName or 'unnamed'
                    tld = domain.Tld or 'unknown'
                    
                    # 设置域名信息指标
                    DOMAIN_INFO.labels(
                        account=self.name,
                        domain_id=domain_id,
                        domain_name=domain_name,
                        tld=tld
                    ).set(1 if domain.BuyStatus == 'ok' else 0)
                    
                    # 设置域名到期时间指标
                    expiration_time = self._parse_date_to_timestamp(domain.ExpirationDate)
                    DOMAIN_EXPIRATION_TIME.labels(
                        account=self.name,
                        domain_id=domain_id,
                        domain_name=domain_name
                    ).set(expiration_time)
                
        except Exception as e:
            logger.error(f"Error collecting DESCRIBEDOMAINNAMELIST metrics for account {self.name}: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
    def _parse_date_to_timestamp(self, date_str):
        """
        将日期字符串转换为Unix时间戳
        """
        if not date_str:
            return 0
            
        try:
            # 解析类似 "2025-10-11" 的日期格式
            dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
            return int(dt.timestamp())
        except Exception as e:
            logger.warning(f"Failed to parse date string {date_str}: {e}")
            return 0
            
    def describe(self):
        """
        描述此收集器提供的指标
        """
        return [
            DOMAIN_TOTAL_COUNT,
            DOMAIN_INFO,
            DOMAIN_EXPIRATION_TIME
        ]