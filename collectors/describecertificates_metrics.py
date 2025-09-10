from collectors.base_collector import BaseCollector, rate_limited_api_call
from prometheus_client import Gauge
import logging
import datetime
import json

# 腾讯云SDK导入
try:
    from tencentcloud.common import credential
    from tencentcloud.common.profile.client_profile import ClientProfile
    from tencentcloud.common.profile.http_profile import HttpProfile
    from tencentcloud.ssl.v20191205 import ssl_client, models
    SDK_AVAILABLE = True
except ImportError:
    # 如果SDK不可用，则设置标志位
    SDK_AVAILABLE = False
    credential = None
    ClientProfile = None
    HttpProfile = None
    ssl_client = None
    models = None

logger = logging.getLogger(__name__)

# 定义模块级指标，避免重复注册
# SSL证书总数指标
SSL_CERTIFICATES_TOTAL = Gauge(
    'tencentcloud_ssl_certificates_total',
    'Total number of SSL certificates',
    ['account']
)

# SSL证书信息指标
SSL_CERTIFICATE_INFO = Gauge(
    'tencentcloud_ssl_certificate_info',
    'SSL certificate information',
    ['account', 'certificate_id', 'domain', 'status']
)

# SSL证书到期时间指标
SSL_CERTIFICATE_EXPIRATION_TIME = Gauge(
    'tencentcloud_ssl_certificate_expiration_time',
    'SSL certificate expiration time (Unix timestamp)',
    ['account', 'certificate_id', 'domain']
)



class DESCRIBECERTIFICATESCollector(BaseCollector):
    """
    腾讯云SSL证书指标收集器
    对应SDK中DescribeCertificates接口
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
            logger.error(f"Missing SecretId/SecretKey credentials for DESCRIBECERTIFICATES collector in account {self.name}")
            self.client = None
            return
            
        # 获取参数配置
        self.certificate_params = self.params if self.params else {}
            
        try:
            # 初始化腾讯云SDK相关配置
            # 实例化认证对象
            cred = credential.Credential(self.ak, self.sk)

            # 实例化HTTP选项
            httpProfile = HttpProfile()
            httpProfile.endpoint = "ssl.tencentcloudapi.com"

            # 实例化客户端选项
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            
            # 实例化请求产品的client对象，此接口不需要region参数
            self.client = ssl_client.SslClient(cred, "", clientProfile)
            
        except Exception as e:
            logger.error(f"Failed to initialize Tencent Cloud SDK for account {self.name}: {e}")
            self.client = None

    def collect(self):
        """
        收集SSL证书指标
        """
        if not self.client:
            logger.warning(f"Tencent Cloud SDK client not initialized for DESCRIBECERTIFICATES collector in account {self.name}")
            return
            
        try:
            from tencentcloud.ssl.v20191205 import models
            
            # 实例化请求对象
            req = models.DescribeCertificatesRequest()
            
            # 设置默认参数，只查询在用的证书（状态为1：已通过）
            default_params = {
                "CertificateStatus": [1],  # 只查询已通过审核的证书
                "Limit": 1000  # 每页最大数量
            }
            
            # 合并用户配置参数和默认参数
            params = {**default_params, **self.certificate_params}
            req.from_json_string(json.dumps(params))
            
            # 控制API请求频率
            rate_limited_api_call()

            # 发起请求
            resp = self.client.DescribeCertificates(req)
            
            # 解析响应数据并更新指标
            # 设置证书总数
            SSL_CERTIFICATES_TOTAL.labels(account=self.name).set(resp.TotalCount or 0)
            
            # 统计即将过期的证书数量
            expiring_count = 0
            
            # 处理每个证书的详细信息
            if resp.Certificates:
                for cert in resp.Certificates:
                    certificate_id = cert.CertificateId or 'unknown'
                    domain = cert.Domain or 'unknown'
                    status = str(cert.Status) if cert.Status is not None else 'unknown'
                    
                    # 设置证书信息指标
                    SSL_CERTIFICATE_INFO.labels(
                        account=self.name,
                        certificate_id=certificate_id,
                        domain=domain,
                        status=status
                    ).set(1)
                    
                    # 设置证书到期时间指标
                    expiration_time = self._parse_datetime_to_timestamp(cert.CertEndTime)
                    SSL_CERTIFICATE_EXPIRATION_TIME.labels(
                        account=self.name,
                        certificate_id=certificate_id,
                        domain=domain
                    ).set(expiration_time)
                    
                        
        except Exception as e:
            logger.error(f"Error collecting DESCRIBECERTIFICATES metrics for account {self.name}: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
    def _parse_datetime_to_timestamp(self, datetime_str):
        """
        将日期时间字符串转换为Unix时间戳
        """
        if not datetime_str:
            return 0
            
        try:
            # 解析类似 "2025-09-01 08:00:00" 的日期时间格式
            dt = datetime.datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")
            return int(dt.timestamp())
        except Exception as e:
            logger.warning(f"Failed to parse datetime string {datetime_str}: {e}")
            return 0
            
    def describe(self):
        """
        描述此收集器提供的指标
        """
        return [
            SSL_CERTIFICATES_TOTAL,
            SSL_CERTIFICATE_INFO,
            SSL_CERTIFICATE_EXPIRATION_TIME
        ]