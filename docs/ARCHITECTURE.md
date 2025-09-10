# 项目架构设计

## 概述

腾讯云Prometheus Exporter采用模块化、可扩展的架构设计，支持多账号监控数据采集。该架构将不同云服务的监控指标采集逻辑进行解耦，便于维护和扩展。

## 核心组件

### 1. 配置管理 (Configuration Management)

配置管理模块负责加载和解析[config.yaml](../config/config.yaml)配置文件，支持多账号配置，每个账号可以独立配置：
- 认证信息（SecretId, SecretKey）
- 监控的服务和端点
- 采集频率
- 模块启用/禁用控制

配置采用继承机制，模块级别的配置会优先使用模块自身配置，如果没有配置则会继承账号级别的配置：
- 认证信息（ak, sk）

这样可以避免重复配置，提高配置文件的简洁性和可维护性。每个模块支持以下配置项：
- `enabled`: 是否启用该模块
- `auth_type`: 认证方式（aksk），默认继承账号配置
- `collection_interval`: 采集间隔，支持多种单位（如：60s, 1m, 1h, 1d）
- `params`: API请求参数，根据不同API支持不同的参数配置

### 2. 认证模块 (Authentication)

认证模块负责处理腾讯云API的认证逻辑，包括：
- 生成符合腾讯云要求的AK/SK请求签名
- 项目使用腾讯云官方SDK进行认证

### 4. 指标收集器 (Collectors)

指标收集器是核心组件，每个云服务都有对应的收集器实现：
- 继承BaseCollector基类
- 实现特定服务的指标采集逻辑
- 将原始API数据转换为Prometheus指标

#### BaseCollector基类

所有具体的收集器都需要继承BaseCollector基类，该基类定义了收集器的接口规范：
- `collect()`: 执行指标收集
- `describe()`: 描述收集器提供的指标

#### 具体收集器实现

目前已实现以下云服务的收集器：

##### DESCRIBEACCOUNTBALANCECollector

收集账户余额相关指标，专门使用AK/SK认证方式和腾讯云SDK，该收集器实现了以下Prometheus指标：

1. `tencentcloud_billing_account_balance`：账户余额（Gauge）
   - 标签：account（账号显示名称）、balance_type（余额类型）
   - balance_type包括：balance, real_balance, cash_account_balance, income_into_account_balance, present_account_balance, freeze_amount, real_credit_balance

2. `tencentcloud_billing_account_owe_amount`：账户欠费金额（Gauge）
   - 标签：account（账号显示名称）

3. `tencentcloud_billing_account_credit_amount`：账户信用额度（Gauge）
   - 标签：account（账号显示名称）

4. `tencentcloud_billing_account_credit_balance`：账户可用信用额度（Gauge）
   - 标签：account（账号显示名称）

##### DESCRIBECOSTEXPLORERSUMMARYCollector

收集成本分析相关指标，专门使用AK/SK认证方式和腾讯云SDK，该收集器实现了以下Prometheus指标：

1. `tencentcloud_cost_explorer_project_cost`：项目月度成本（Gauge）
   - 标签：account（账号显示名称）、project（项目名称）、time（时间）

2. `tencentcloud_cost_explorer_project_total_cost`：项目总成本（Gauge）
   - 标签：account（账号显示名称）、project（项目名称）

3. `tencentcloud_cost_explorer_total_cost`：账户月度总成本（Gauge）
   - 标签：account（账号显示名称）、time（时间）

4. `tencentcloud_cost_explorer_total_cost_sum`：账户总成本（Gauge）
   - 标签：account（账号显示名称）

##### DESCRIBEINSTANCESCollector

收集CVM实例相关指标，专门使用AK/SK认证方式和腾讯云SDK，该收集器实现了以下Prometheus指标：

1. `tencentcloud_cvm_instances_total`：CVM实例总数（Gauge）
   - 标签：account（账号显示名称）、region（区域）

2. `tencentcloud_cvm_instance_state`：CVM实例状态（Gauge）
   - 标签：account（账号显示名称）、region（区域）、instance_id（实例ID）、instance_name（实例名称）
   - 状态值：0:已停止, 1:运行中, 2:创建中/启动中/停止中/重启中, 3:销毁中/关机中, 4:隔离中/已隔离

3. `tencentcloud_cvm_instance_charge_type`：CVM实例计费模式（Gauge）
   - 标签：account（账号显示名称）、region（区域）、instance_id（实例ID）、instance_name（实例名称）
   - 状态值：0:未知, 1:包年包月, 2:按量计费, 3:CDH付费

4. `tencentcloud_cvm_instance_expired_time`：CVM实例到期时间（Gauge）
   - 标签：account（账号显示名称）、region（区域）、instance_id（实例ID）、instance_name（实例名称）
   - 值：Unix时间戳

##### DESCRIBEDOMAINNAMELISTCollector

收集域名列表相关指标，专门使用AK/SK认证方式和腾讯云SDK，该收集器实现了以下Prometheus指标：

1. `tencentcloud_domain_total_count`：域名总数（Gauge）
   - 标签：account（账号显示名称）

2. `tencentcloud_domain_info`：域名信息（Gauge）
   - 标签：account（账号显示名称）、domain_id（域名ID）、domain_name（域名）、tld（顶级域名）
   - 值：1表示正常，0表示异常

3. `tencentcloud_domain_expiration_time`：域名到期时间（Gauge）
   - 标签：account（账号显示名称）、domain_id（域名ID）、domain_name（域名）
   - 值：Unix时间戳

##### DESCRIBECERTIFICATESCollector

收集SSL证书相关指标，专门使用AK/SK认证方式和腾讯云SDK，该收集器实现了以下Prometheus指标：

1. `tencentcloud_ssl_certificates_total`：SSL证书总数（Gauge）
   - 标签：account（账号显示名称）

2. `tencentcloud_ssl_certificate_info`：SSL证书信息（Gauge）
   - 标签：account（账号显示名称）、certificate_id（证书ID）、domain（域名）、status（状态）

3. `tencentcloud_ssl_certificate_expiration_time`：SSL证书到期时间（Gauge）
   - 标签：account（账号显示名称）、certificate_id（证书ID）、domain（域名）
   - 值：Unix时间戳


## 5. 主程序 (Main Application)

主程序负责协调各组件工作，包括：
- 启动Prometheus HTTP服务器
- 加载配置文件
- 动态创建收集器实例
- 定时触发指标采集
- 提供自监控指标

### 自监控指标

为了监控Exporter自身的运行状态，项目提供了以下自监控指标：

1. `exporter_collector_up`：收集器运行状态（Gauge）
   - 标签：collector（收集器名称）、account（账号名称）
   - 状态值：1表示正常运行，0表示异常

2. `exporter_collector_scrape_duration_seconds`：收集器采集耗时（Histogram）
   - 标签：collector（收集器名称）、account（账号名称）

3. `exporter_scrape_errors_total`：采集错误总数（Counter）
   - 标签：collector（收集器名称）、account（账号名称）、error_type（错误类型）

## 6. 数据流转图

### Exporter内部数据流转图

以下图表展示了Exporter内部各组件之间的数据流转关系：

```mermaid
graph TD
A[主程序] --> B[配置管理]

A --> E[指标收集器]
A --> N[Prometheus HTTP服务]
B --> F[配置文件]

E --> G[基类收集器]
G --> H[账户余额收集器]
G --> I[成本收集器]
G --> J[实例收集器]
G --> K[域名收集器]
G --> L[证书收集器]

H --> N
I --> N
J --> N
K --> N
L --> N

N --> O[Prometheus Server]

style A fill:#FFE4B5,stroke:#333
style B fill:#E6E6FA,stroke:#333
style E fill:#E6E6FA,stroke:#333
style G fill:#DDA0DD,stroke:#333
style H fill:#87CEEB,stroke:#333
style I fill:#87CEEB,stroke:#333
style J fill:#87CEEB,stroke:#333
style K fill:#87CEEB,stroke:#333
style L fill:#87CEEB,stroke:#333
style N fill:#98FB98,stroke:#333
style O fill:#FFA07A,stroke:#333
```

## 7. 数据流转时序图

```mermaid
sequenceDiagram
    participant P as Prometheus Server
    participant E as Exporter
    participant C as 腾讯云SDK
Note over P, C: 一次完整的抓取周期
P->>+E: HTTP GET /metrics
E->>E: 加载配置文件
loop 每个启用的收集器
    E->>+C: 调用腾讯云SDK
    C-->>E: 返回数据
    E->>E: 数据处理数据并更新指标
end
E-->>-P: 返回指标数据
Note left of P: 接收并存储指标
```