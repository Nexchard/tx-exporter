# Tencent Cloud Prometheus Exporter

一个可扩展的Prometheus Exporter，用于从腾讯云服务收集监控指标。

## 功能特点

- 支持多个腾讯云账号的数据采集
- 模块化设计，易于扩展新的云服务指标采集器
- 可配置的采集频率和指标标签
- 内置自监控指标，便于跟踪Exporter运行状态
- 支持模块级别的启用/禁用控制
- 支持AK/SK认证方式（通过腾讯云官方SDK）

## 自监控指标

Exporter提供以下自监控指标，用于监控Exporter自身的运行状态：

- `exporter_collector_up`：收集器是否正常工作（1表示正常，0表示异常）
- `exporter_collector_scrape_duration_seconds`：收集器抓取耗时
- `exporter_scrape_errors_total`：抓取错误总数

## 项目结构

```
tencent-cloud-exporter/
├── config/
│   └── config.yaml               # 主配置文件
├── collectors/                   # 采集器模块目录
│   ├── __init__.py
│   ├── base_collector.py         # 采集器基类，封装通用逻辑
│   ├── describeaccountbalance_metrics.py  # DescribeAccountBalance API采集器
│   ├── describecostexplorersummary_metrics.py  # DescribeCostExplorerSummary API采集器
│   ├── describeinstances_metrics.py  # DescribeInstances API采集器
│   ├── describedomainnamelist_metrics.py  # DescribeDomainNameList API采集器
│   └── describecertificates_metrics.py  # DescribeCertificates API采集器
├── utils/
├── app.py                        # 主程序入口，启动HTTP服务器和调度采集任务
├── pyproject.toml                # 项目配置和依赖管理文件
├── docs/                         # 文档目录
│   ├── METRICS.md                # 指标文档
│   ├── COLLECTOR_DEVELOPMENT_GUIDE.md # 采集器开发指南
│   └── ARCHITECTURE.md            # 架构设计文档
└── README.md                     # 项目说明文档
```

## 配置说明

配置文件支持多个腾讯云账号的配置，每个账号可以设置不同的认证信息和多个监控模块。每个模块可以独立配置：

- 是否启用(enabled)
- 采集间隔(collection_interval)

对于AK/SK认证方式，需要提供:

- ak: SecretId
- sk: SecretKey

### 配置继承机制

配置采用继承机制，模块级别的配置会优先使用模块自身配置，如果没有配置则会继承账号级别的配置：

- 认证信息（ak, sk等）
- 项目和区域信息（project_id, region）
- 其他通用配置

这样可以避免重复配置，提高配置文件的简洁性和可维护性。

## 数据采集机制

Exporter采用主动采集模式，定期请求腾讯云API获取数据并存储在内存中。当Prometheus请求/metrics端点时，直接返回已采集的数据，不会在收到请求时再去请求腾讯云API。

采集间隔由配置文件中各模块的`collection_interval`参数决定。系统会使用所有启用模块中最小的`collection_interval`值作为实际的采集间隔。

### collection_interval配置说明

`collection_interval`参数支持多种配置方式：

1. **纯数字**：表示秒数

   - `collection_interval: 60` 表示60秒

2. **带单位的字符串**：支持以下单位

   - 秒：`s`, `sec`, `second`, `seconds`
   - 分钟：`m`, `min`, `minute`, `minutes`
   - 小时：`h`, `hr`, `hour`, `hours`
   - 天：`d`, `day`, `days`

   示例：

   - `collection_interval: "1m"` 表示1分钟
   - `collection_interval: "1h"` 表示1小时
   - `collection_interval: "1d"` 表示1天

## 收集器说明

### DescribeAccountBalance收集器 (describeaccountbalance_metrics.py)

用于收集腾讯云账户中的余额信息，专门使用AK/SK认证方式，提供了以下指标：

- `tencentcloud_billing_account_balance`：账户余额
  - 标签：account（账号显示名称）、balance_type（余额类型）
  - balance_type包括：balance, real_balance, cash_account_balance, income_into_account_balance, present_account_balance, freeze_amount, real_credit_balance

- `tencentcloud_billing_account_owe_amount`：账户欠费金额
  - 标签：account（账号显示名称）

- `tencentcloud_billing_account_credit_amount`：账户信用额度
  - 标签：account（账号显示名称）

- `tencentcloud_billing_account_credit_balance`：账户可用信用额度
  - 标签：account（账号显示名称）

该收集器不需要API请求参数。

详细指标说明请参考 [METRICS.md](./docs/METRICS.md) 文档。

### DescribeCostExplorerSummary收集器 (describecostexplorersummary_metrics.py)

用于收集腾讯云账户的成本分析信息，专门使用AK/SK认证方式，提供了以下指标：

- `tencentcloud_cost_explorer_project_cost`：项目月度成本
  - 标签：account（账号显示名称）、project（项目名称）、time（时间）

- `tencentcloud_cost_explorer_project_total_cost`：项目总成本
  - 标签：account（账号显示名称）、project（项目名称）

- `tencentcloud_cost_explorer_total_cost`：账户月度总成本
  - 标签：account（账号显示名称）、time（时间）

- `tencentcloud_cost_explorer_total_cost_sum`：账户总成本
  - 标签：account（账号显示名称）

该收集器会自动计算时间范围，默认以上个月最后一天为结束时间，往前推算12个月作为开始时间。

详细指标说明请参考 [METRICS.md](./docs/METRICS.md) 文档。

### DescribeInstances收集器 (describeinstances_metrics.py)

用于收集腾讯云CVM实例信息，专门使用AK/SK认证方式，提供了以下指标：

- `tencentcloud_cvm_instances_total`：CVM实例总数
  - 标签：account（账号显示名称）、region（区域）

- `tencentcloud_cvm_instance_state`：CVM实例状态
  - 标签：account（账号显示名称）、region（区域）、instance_id（实例ID）、instance_name（实例名称）

- `tencentcloud_cvm_instance_charge_type`：CVM实例计费模式
  - 标签：account（账号显示名称）、region（区域）、instance_id（实例ID）、instance_name（实例名称）

- `tencentcloud_cvm_instance_expired_time`：CVM实例到期时间
  - 标签：account（账号显示名称）、region（区域）、instance_id（实例ID）、instance_name（实例名称）

该收集器支持单region和多region配置。

详细指标说明请参考 [METRICS.md](./docs/METRICS.md) 文档。

### DescribeDomainNameList收集器 (describedomainnamelist_metrics.py)

用于收集腾讯云域名信息，专门使用AK/SK认证方式，提供了以下指标：

- `tencentcloud_domain_total_count`：域名总数
  - 标签：account（账号显示名称）

- `tencentcloud_domain_info`：域名信息
  - 标签：account（账号显示名称）、domain_id（域名ID）、domain_name（域名）、tld（顶级域名）

- `tencentcloud_domain_expiration_time`：域名到期时间
  - 标签：account（账号显示名称）、domain_id（域名ID）、domain_name（域名）

该收集器不需要API请求参数。

详细指标说明请参考 [METRICS.md](./docs/METRICS.md) 文档。

### DescribeCertificates收集器 (describecertificates_metrics.py)

用于收集腾讯云SSL证书信息，专门使用AK/SK认证方式，提供了以下指标：

- `tencentcloud_ssl_certificates_total`：SSL证书总数
  - 标签：account（账号显示名称）

- `tencentcloud_ssl_certificate_info`：SSL证书信息
  - 标签：account（账号显示名称）、certificate_id（证书ID）、domain（域名）、status（状态）

- `tencentcloud_ssl_certificate_expiration_time`：SSL证书到期时间
  - 标签：account（账号显示名称）、certificate_id（证书ID）、domain（域名）

该收集器默认只查询状态为"已通过"(Status=1)的证书。

详细指标说明请参考 [METRICS.md](./docs/METRICS.md) 文档。

### 示例收集器 (example_metrics.py)

用于演示如何开发新的收集器，提供了以下指标：

- `tencentcloud_bss_example_resource_total_count`：账户中示例资源总数
- `tencentcloud_bss_example_resource_status`：示例资源状态 (0:未生效, 1:生效中, 2:已用完, 3:已失效, 4:已退订)

## 安装与运行

### 安装步骤

1. **安装uv工具**
   ```bash
   # 使用官方脚本安装uv（推荐）
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **安装Python**
   ```bash
   # 使用uv安装Python（推荐方式）
   uv python install 3.11
   ```

3. **获取项目文件**
   ```bash
   # 克隆项目仓库
   git clone https://github.com/Nexchard/tx-exporter.git /opt/tx-exporter
   
   # 切换到项目目录
   cd /opt/tx-exporter
   
   # 安装项目依赖
   uv sync
   ```
   
5. **配置服务**
   ```bash
   # 复制服务文件
   cp /opt/tx-exporter/tx-exporter.service /etc/systemd/system/
   
   # 重新加载systemd配置
   systemctl daemon-reload
   
   # 启用服务
   systemctl enable tx-exporter
   ```

6. **配置华为云认证信息**
   ```bash
   # 编辑配置文件
   vim /opt/tx-exporter/config/config.yaml
   
   # 根据需要填写华为云AK/SK或用户名密码等认证信息
   ```

7. **启动服务**
   ```bash
   # 启动服务
   systemctl start tx-exporter
   
   # 检查服务状态
   systemctl status tx-exporter
   
   # 查看日志
   journalctl -u tx-exporter -f
   ```

### 验证部署

启动服务后，可以通过以下方式验证部署是否成功：

1. **检查服务状态**
   ```bash
   systemctl status tx-exporter
   ```

2. **检查监听端口**
   ```bash
   netstat -tlnp | grep 9091
   ```

3. **查看指标**
   ```bash
   curl http://localhost:9091/metrics
   ```

### 更新项目

要更新项目到最新版本：

1. **停止服务**
   ```bash
   systemctl stop tx-exporter
   ```

2. **备份配置文件**
   ```bash
   cp /opt/tx-exporter/config/config.yaml /opt/tx-exporter/config/config.yaml.backup
   ```

3. **更新代码**
   ```bash
   # 进入项目目录
   cd /opt/tx-exporter
   
   # 拉取最新代码
   git pull
   ```

4. **更新依赖**
   ```bash
   # 切换到项目目录
   cd /opt/tx-exporter
   
   # 使用uv更新依赖
   uv sync
   ```

5. **恢复配置文件**
   ```bash
   cp /opt/tx-exporter/config/config.yaml.backup /opt/tx-exporter/config/config.yaml
   ```

6. **启动服务**
   ```bash
   systemctl start tx-exporter
   ```

## 配置文件示例

```yaml
# 腾讯云Exporter配置文件示例

exporter:
  # Exporter监听端口
  port: 9091
  # Exporter监听地址
  address: "0.0.0.0"
  # 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
  log_level: "INFO"
  
# 多账号配置
# 注意：请将下面的认证信息替换为您从腾讯云获取的真实凭证
# 获取方式：登录腾讯云控制台 -> 访问管理 -> 访问密钥 -> API密钥管理
tencent_cloud_accounts:
  - name: "your_account_name"  # 替换为您的账号名
    auth:
      # AK/SK认证方式所需信息
      ak: "your_secret_id"      # 替换为您的SecretId
      sk: "your_secret_key"     # 替换为您的SecretKey
    modules:
      # 账户余额查询模块 - 对应腾讯云DescribeAccountBalance接口
      describeaccountbalance:
        enabled: true                  # 是否启用该模块
        collection_interval: "1h"       # 采集间隔：支持多种单位（如：60s, 1m, 1h, 1d）
        
      # 成本分析模块 - 对应腾讯云DescribeCostExplorerSummary接口
      describecostexplorersummary:
        enabled: true                           # 是否启用该模块
        collection_interval: "1d"               # 采集间隔：支持多种单位（如：60s, 1m, 1h, 1d）
        params:                                 # API请求参数配置
          BillType: "1"                         # 账单类型：1-费用账单、2-消耗账单
          PeriodType: "month"                   # 统计周期：日-day，月-month
          Dimensions: "project"                 # 分类维度：project-项目
          FeeType: "cost"                       # 费用类型：cost-总费用，totalCost-原价费用
          PageSize: 100                         # 每页数量
          PageNo: 1                             # 起始页
          
      # CVM实例查询模块 - 对应腾讯云DescribeInstances接口
      describeinstances:
        enabled: true                           # 是否启用该模块
        collection_interval: "5m"               # 采集间隔：支持多种单位（如：60s, 1m, 1h, 1d）
        region: "ap-guangzhou"                  # 区域参数
        
      # 域名列表查询模块 - 对应腾讯云DescribeDomainNameList接口
      describedomainnamelist:
        enabled: true                           # 是否启用该模块
        collection_interval: "1h"               # 采集间隔：支持多种单位（如：60s, 1m, 1h, 1d）
        
      # SSL证书查询模块 - 对应腾讯云DescribeCertificates接口
      describecertificates:
        enabled: true                           # 是否启用该模块
        collection_interval: "1h"               # 采集间隔：支持多种单位（如：60s, 1m, 1h, 1d）
        params:                                 # API请求参数配置
          CertificateStatus:                    # 证书状态：1 = 已通过
            - 1
          Limit: 1000                           # 每页数量
        
      # 示例：需要region参数的API模块配置（如CVM实例查询）
      # describe_instances:
      #   enabled: false                 # 是否启用该模块
      #   collection_interval: "5m"      # 采集间隔
      #   region: "ap-beijing"           # 区域参数（需要时添加）
```

## 指标查询示例

可以通过Prometheus查询语言(PromQL)查询指标：

1. 查询账户余额：

```
tencentcloud_billing_account_balance{account="your_account_name", balance_type="real_balance"}
```

2. 查询账户欠费金额：

```
tencentcloud_billing_account_owe_amount{account="your_account_name"}
```

## 故障排除

如果遇到问题，请检查以下几点：

1. 确保配置文件中的认证信息正确无误
2. 确认网络连接正常，可以访问腾讯云API
3. 检查日志输出，查看是否有错误信息
4. 确认配置的AK/SK具有相应的API访问权限

## 开发新的收集器

请参考 [COLLECTOR_DEVELOPMENT_GUIDE.md](./docs/COLLECTOR_DEVELOPMENT_GUIDE.md) 文档了解如何开发新的收集器。

## 架构设计

请参考 [ARCHITECTURE.md](./docs/ARCHITECTURE.md) 文档了解项目的整体架构设计。

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。

## 许可证

本项目采用MIT许可证。