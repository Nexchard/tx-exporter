from collectors.base_collector import BaseCollector, rate_limited_api_call
from prometheus_client import Gauge
import logging
import datetime
import json
from dateutil.relativedelta import relativedelta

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
# 项目成本指标
PROJECT_COST = Gauge(
    'tencentcloud_cost_explorer_project_cost',
    'Project cost by month',
    ['account', 'project', 'time']
)

# 项目总成本指标
PROJECT_TOTAL_COST = Gauge(
    'tencentcloud_cost_explorer_project_total_cost',
    'Project total cost',
    ['account', 'project']
)

# 总成本指标
TOTAL_COST = Gauge(
    'tencentcloud_cost_explorer_total_cost',
    'Total cost by month',
    ['account', 'time']
)

# 总成本总计指标
TOTAL_COST_SUM = Gauge(
    'tencentcloud_cost_explorer_total_cost_sum',
    'Total cost sum',
    ['account']
)


class DESCRIBECOSTEXPLORERSUMMARYCollector(BaseCollector):
    """
    腾讯云成本分析指标收集器
    对应SDK中DescribeCostExplorerSummary接口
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
            logger.error(f"Missing SecretId/SecretKey credentials for DESCRIBECOSTEXPLORERSUMMARY collector in account {self.name}")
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

    def _calculate_time_range(self):
        """
        计算时间范围：上个月最后一天作为结束时间，往前推12个月作为开始时间
        """
        # 获取当前日期
        today = datetime.date.today()
        
        # 计算上个月最后一天作为结束时间
        end_date = today.replace(day=1) - datetime.timedelta(days=1)
        end_time = end_date.strftime("%Y-%m-%d 23:59:59")
        
        # 往前推12个月作为开始时间
        start_date = end_date - relativedelta(months=11)
        start_date = start_date.replace(day=1)
        start_time = start_date.strftime("%Y-%m-%d 00:00:00")
        
        return start_time, end_time

    def collect(self):
        """
        收集成本分析指标
        """
        if not self.client:
            logger.warning(f"Tencent Cloud SDK client not initialized for DESCRIBECOSTEXPLORERSUMMARY collector in account {self.name}")
            return
            
        try:
            from tencentcloud.billing.v20180709 import models
            
            # 计算时间范围
            begin_time, end_time = self._calculate_time_range()
            
            # 获取参数配置，默认值参考用户提供的参数
            bill_type = self.params.get('BillType', '1')
            period_type = self.params.get('PeriodType', 'month')
            dimensions = self.params.get('Dimensions', 'project')
            fee_type = self.params.get('FeeType', 'cost')
            page_size = self.params.get('PageSize', 100)
            page_no = self.params.get('PageNo', 1)
            
            # 实例化请求对象
            req = models.DescribeCostExplorerSummaryRequest()
            params = {
                "BeginTime": begin_time,
                "EndTime": end_time,
                "BillType": bill_type,
                "PeriodType": period_type,
                "Dimensions": dimensions,
                "FeeType": fee_type,
                "PageSize": page_size,
                "PageNo": page_no
            }
            req.from_json_string(json.dumps(params))
            
            # 控制API请求频率
            rate_limited_api_call()

            # 发起请求
            resp = self.client.DescribeCostExplorerSummary(req)
            
            # 解析响应数据并更新指标
            # 处理各项目成本明细
            if resp.Detail:
                for detail in resp.Detail:
                    project_name = detail.Name
                    total_cost = float(detail.Total) if detail.Total else 0.0
                    PROJECT_TOTAL_COST.labels(account=self.name, project=project_name).set(total_cost)
                    
                    # 处理每月明细
                    if detail.TimeDetail:
                        for time_detail in detail.TimeDetail:
                            time_str = time_detail.Time
                            money = float(time_detail.Money) if time_detail.Money else 0.0
                            PROJECT_COST.labels(account=self.name, project=project_name, time=time_str).set(money)
            
            # 处理总成本明细
            if resp.TotalDetail and resp.TotalDetail.TimeDetail:
                total_sum = float(resp.TotalDetail.Total) if resp.TotalDetail.Total else 0.0
                TOTAL_COST_SUM.labels(account=self.name).set(total_sum)
                
                for time_detail in resp.TotalDetail.TimeDetail:
                    time_str = time_detail.Time
                    money = float(time_detail.Money) if time_detail.Money else 0.0
                    TOTAL_COST.labels(account=self.name, time=time_str).set(money)
                
        except Exception as e:
            logger.error(f"Error collecting DESCRIBECOSTEXPLORERSUMMARY metrics for account {self.name}: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
    def describe(self):
        """
        描述此收集器提供的指标
        """
        return [
            PROJECT_COST,
            PROJECT_TOTAL_COST,
            TOTAL_COST,
            TOTAL_COST_SUM
        ]