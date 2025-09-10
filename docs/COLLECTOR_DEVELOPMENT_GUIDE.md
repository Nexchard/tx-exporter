# 腾讯云Exporter采集器开发指南

本文档详细说明如何向腾讯云Exporter项目添加新的采集器，包括设计原则、实现步骤、注意事项以及相关配置。

## 1. 项目架构概述

腾讯云Exporter采用模块化设计，支持多账号监控数据采集。主要组件包括：

- **配置管理**：加载和解析配置文件
- **认证模块**：处理腾讯云API认证逻辑
- **指标收集器**：每个云服务都有对应的收集器实现
- **主程序**：协调各组件工作

## 2. 采集器设计原则

### 2.1 基本要求

1. 所有采集器必须继承 `BaseCollector` 基类
2. 必须实现 `collect()` 和 `describe()` 抽象方法
3. 指标命名遵循 `tencentcloud_<服务名>_<指标名>` 格式
4. 使用模块级变量定义指标，避免重复注册

### 2.2 认证方式

项目当前仅支持AK/SK认证方式：

1. **AK/SK认证**：适用于大部分腾讯云API

### 2.3 错误处理

1. 添加完善的异常捕获机制
2. 记录详细的错误日志
3. 确保单个收集器出错不影响整个项目运行

## 3. 添加新采集器步骤

### 3.1 创建采集器文件

1. 在 `collectors/` 目录下创建新的采集器文件，命名格式为 `<模块名>_metrics.py`
2. 文件名应使用全小写，避免驼峰式命名，模块名中不应包含下划线或其他特殊符号
3. 模块名应与配置文件中使用的模块名保持一致

示例：创建CVM云服务器采集器
```bash
touch collectors/cvm_metrics.py
```

### 3.2 实现采集器类

```python
from collectors.base_collector import BaseCollector
from prometheus_client import Gauge
import logging

# 腾讯云SDK导入
try:
    from tencentcloud.common import credential
    from tencentcloud.common.profile.client_profile import ClientProfile
    from tencentcloud.common.profile.http_profile import HttpProfile
    from tencentcloud.cvm.v20170312 import cvm_client, models
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False

logger = logging.getLogger(__name__)

# 模块级指标定义
CVM_COUNT = Gauge(
    'tencentcloud_cvm_total', 
    'Total number of CVM instances',
    ['account', 'region']
)

class CvmCollector(BaseCollector):
    """
    CVM云服务器指标采集器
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
            logger.error(f"Missing SecretId/SecretKey credentials for CVM collector in account {self.name}")
            self.client = None
            return
            
        try:
            # 初始化腾讯云SDK相关配置
            # 实例化认证对象
            cred = credential.Credential(self.ak, self.sk)

            # 实例化HTTP选项
            httpProfile = HttpProfile()
            httpProfile.endpoint = "cvm.tencentcloudapi.com"

            # 实例化客户端选项
            clientProfile = ClientProfile()
            clientProfile.httpProfile = httpProfile
            
            # 实例化请求产品的client对象
            self.client = cvm_client.CvmClient(cred, self.region or "ap-beijing", clientProfile)
            
        except Exception as e:
            logger.error(f"Failed to initialize Tencent Cloud SDK for account {self.name}: {e}")
            self.client = None
        
        # 注意：不要在这里定义指标，应在模块级别定义
        
    def collect(self):
        """
        收集CVM指标
        """
        if not self.client:
            logger.warning(f"Tencent Cloud SDK client not initialized for CVM collector in account {self.name}")
            return
            
        try:
            # 实例化请求对象
            req = models.DescribeInstancesRequest()
            params = {}
            req.from_json_string("{}")

            # 发起请求
            resp = self.client.DescribeInstances(req)
            
            # 解析响应数据并更新指标
            CVM_COUNT.labels(account=self.name, region=self.region or "ap-beijing").set(resp.TotalCount or 0)
            
        except Exception as e:
            logger.error(f"Error collecting CVM metrics for account {self.name}: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")

    def describe(self):
        """
        描述此收集器提供的指标
        """
        return [CVM_COUNT]
```

### 3.3 定义指标

在采集器文件的模块级别定义指标，避免重复注册。指标命名应遵循规范：
- 使用 `tencentcloud_<服务名>_<指标名>` 格式
- 指标名称应能清晰表达指标含义
- 合理使用标签（labels）来区分不同维度的数据

### 3.4 实现collect方法

`collect()` 方法是采集器的核心，负责：
1. 调用腾讯云API获取数据
2. 解析API响应
3. 更新Prometheus指标

### 3.5 实现describe方法

`describe()` 方法用于描述收集器提供的指标，返回一个包含所有指标对象的列表。

## 4. 认证配置

### 4.1 AK/SK认证

腾讯云API的AK/SK认证方式需要以下配置项：
- `ak`: SecretId
- `sk`: SecretKey

API调用所需的其他参数（如service、action、version等）应在采集器类中硬编码定义。

## 5. 配置文件示例

在 `config/config.yaml` 文件中添加新模块的配置：

```yaml
tencent_cloud_accounts:
  - name: "your_account_name"
    auth:
      ak: "your_secret_id"
      sk: "your_secret_key"
    modules:
      cvm:
        enabled: true
        collection_interval: "5m"
        region: "ap-beijing"  # 需要region参数的API需配置此项
```

### 配置层级说明

配置支持两级结构：
1. **模块级别**：优先使用模块自身配置的参数
2. **账号级别**：如果模块未配置相关参数，则继承账号级别的参数配置

```yaml
tencent_cloud_accounts:
  - name: "your_account_name"
    auth:
      ak: "your_secret_id"
      sk: "your_secret_key"
      region: "ap-shanghai"  # 账号级别的默认region
    modules:
      cvm:
        enabled: true
        collection_interval: "5m"
        region: "ap-beijing"  # 模块级别的region（优先使用）
```

## 6. 参数处理策略

### 6.1 API固定参数

对于腾讯云API调用所需的固定参数（如service、action、version、endpoint等），应在采集器类中定义为类常量：

```python
class ExampleCollector(BaseCollector):
    SERVICE = 'cvm'
    ACTION = 'DescribeInstances'
    VERSION = '2017-03-12'
    ENDPOINT = 'https://cvm.tencentcloudapi.com'
    DEFAULT_REGION = 'ap-beijing'
```

### 6.2 可变参数

对于可能需要根据不同账号或模块配置变化的参数（如region），应通过配置文件进行配置：

```yaml
# config.yaml
region: "ap-beijing"
```

### 6.3 参数传递

在调用API时，根据API的具体要求传递相应参数：

```python
# 需要region参数的API
response = self.http_client.post(
    url=self.ENDPOINT,
    auth_type=self.auth_type,
    ak=self.ak,
    sk=self.sk,
    project_id=self.project_id,
    region=self.region or self.DEFAULT_REGION,
    service=self.SERVICE,
    action=self.ACTION,
    version=self.VERSION,
    json={}
)

# 不需要region参数的API
response = self.http_client.post(
    url=self.ENDPOINT,
    auth_type=self.auth_type,
    ak=self.ak,
    sk=self.sk,
    project_id=self.project_id,
    service=self.SERVICE,
    action=self.ACTION,
    version=self.VERSION,
    json={}
)
```

## 7. 测试验证

开发完成后，应进行以下测试：
1. 确保采集器能正确加载
2. 验证指标能正确暴露给Prometheus
3. 检查日志输出是否正常
4. 测试异常情况下的错误处理

## 8. 最佳实践

1. **性能优化**：合理设置采集间隔，避免对API造成过大压力
2. **错误处理**：完善异常捕获，确保单个采集器出错不影响其他采集器
3. **日志记录**：添加详细的日志记录，便于问题排查
4. **代码复用**：将通用功能封装成工具函数或类
5. **文档更新**：及时更新相关文档，便于其他开发者理解和使用
6. **参数设计**：将固定参数硬编码在采集器中，将可变参数通过配置文件配置
7. **配置简化**：避免在配置文件中添加不必要的配置项，保持配置文件简洁