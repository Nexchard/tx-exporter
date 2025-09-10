from collectors.base_collector import BaseCollector, rate_limited_api_call
from prometheus_client import Gauge
import logging

# 腾讯云SDK导入
try:
    from tencentcloud.common import credential
    from tencentcloud.common.profile.client_profile import ClientProfile
    from tencentcloud.common.profile.http_profile import HttpProfile
    from tencentcloud.billing.v20180709 import billing_client, models
    SDK_AVAILABLE = True
except ImportError:
    # 如果SDK不可用，则设置标志位
    SDK_AVAILABLE = False
    credential = None
    ClientProfile = None
    HttpProfile = None
    billing_client = None
    models = None

logger = logging.getLogger(__name__)

# 定义模块级指标，避免重复注册
# 账户余额指标
ACCOUNT_BALANCE = Gauge(
    'tencentcloud_billing_account_balance',
    'Account balance in cents',
    ['account', 'balance_type']
)

# 账户欠费金额指标
ACCOUNT_OWE_AMOUNT = Gauge(
    'tencentcloud_billing_account_owe_amount',
    'Account owe amount in cents',
    ['account']
)

# 账户信用额度指标
ACCOUNT_CREDIT_AMOUNT = Gauge(
    'tencentcloud_billing_account_credit_amount',
    'Account credit amount in cents',
    ['account']
)

# 账户可用信用额度指标
ACCOUNT_CREDIT_BALANCE = Gauge(
    'tencentcloud_billing_account_credit_balance',
    'Account credit balance in cents',
    ['account']
)


class DESCRIBEACCOUNTBALANCECollector(BaseCollector):
    """
    腾讯云账户余额指标收集器
    对应SDK中DescribeAccountBalance接口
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
            logger.error(f"Missing SecretId/SecretKey credentials for DESCRIBEACCOUNTBALANCE collector in account {self.name}")
            self.client = None
            return
            
        try:
            # 初始化腾讯云SDK相关配置
            # 实例化认证对象
            cred = credential.Credential(self.ak, self.sk)

            # 实例化HTTP选项
            httpProfile = HttpProfile()
            httpProfile.endpoint = "billing.tencentcloudapi.com"

            # 实例化客户端选项
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            
            # 实例化请求产品的client对象
            self.client = billing_client.BillingClient(cred, "", clientProfile)
            
        except Exception as e:
            logger.error(f"Failed to initialize Tencent Cloud SDK for account {self.name}: {e}")
            self.client = None

    def collect(self):
        """
        收集账户余额指标
        """
        if not self.client:
            logger.warning(f"Tencent Cloud SDK client not initialized for DESCRIBEACCOUNTBALANCE collector in account {self.name}")
            return
            
        try:
            from tencentcloud.billing.v20180709 import models
            
            # 实例化请求对象
            req = models.DescribeAccountBalanceRequest()
            params = {}
            req.from_json_string("{}")
            
            # 控制API请求频率
            rate_limited_api_call()

            # 发起请求
            resp = self.client.DescribeAccountBalance(req)
            
            # 解析响应数据并更新指标
            # Balance - 接口做过变更,为兼容老接口,本字段与RealBalance相同,为当前真实可用余额,单位 分
            ACCOUNT_BALANCE.labels(account=self.name, balance_type='balance').set(resp.Balance or 0)
            
            # RealBalance - 当前真实可用余额,单位 分
            ACCOUNT_BALANCE.labels(account=self.name, balance_type='real_balance').set(resp.RealBalance or 0)
            
            # CashAccountBalance - 现金账户余额,单位 分
            ACCOUNT_BALANCE.labels(account=self.name, balance_type='cash_account_balance').set(resp.CashAccountBalance or 0)
            
            # IncomeIntoAccountBalance - 收益转入账户余额,单位 分
            ACCOUNT_BALANCE.labels(account=self.name, balance_type='income_into_account_balance').set(resp.IncomeIntoAccountBalance or 0)
            
            # PresentAccountBalance - 赞助账户余额,单位 分
            ACCOUNT_BALANCE.labels(account=self.name, balance_type='present_account_balance').set(resp.PresentAccountBalance or 0)
            
            # FreezeAmount - 冻结金额,单位 分
            ACCOUNT_BALANCE.labels(account=self.name, balance_type='freeze_amount').set(resp.FreezeAmount or 0)
            
            # OweAmount - 欠费金额,单位 分
            ACCOUNT_OWE_AMOUNT.labels(account=self.name).set(resp.OweAmount or 0)
            
            # CreditAmount - 信用额度,单位 分
            ACCOUNT_CREDIT_AMOUNT.labels(account=self.name).set(resp.CreditAmount or 0)
            
            # CreditBalance - 可用信用额度,单位 分
            ACCOUNT_CREDIT_BALANCE.labels(account=self.name).set(resp.CreditBalance or 0)
            
            # RealCreditBalance - 真实可用信用额度,单位 分
            ACCOUNT_BALANCE.labels(account=self.name, balance_type='real_credit_balance').set(resp.RealCreditBalance or 0)
                
        except Exception as e:
            logger.error(f"Error collecting DESCRIBEACCOUNTBALANCE metrics for account {self.name}: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
    def describe(self):
        """
        描述此收集器提供的指标
        """
        return [
            ACCOUNT_BALANCE,
            ACCOUNT_OWE_AMOUNT,
            ACCOUNT_CREDIT_AMOUNT,
            ACCOUNT_CREDIT_BALANCE
        ]