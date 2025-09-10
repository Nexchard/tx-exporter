# 腾讯云Exporter指标文档

本文档详细列出了腾讯云Exporter暴露的所有Prometheus指标，按照收集器进行分类，并提供每个指标的描述、标签和使用方法。

## 目录

- [自监控指标](#自监控指标)
- [DescribeAccountBalance收集器](#describeaccountbalance收集器)
- [DescribeCostExplorerSummary收集器](#describecostexplorersummary收集器)
- [DescribeInstances收集器](#describeinstances收集器)
- [DescribeDomainNameList收集器](#describedomainnamelist收集器)
- [DescribeCertificates收集器](#describecertificates收集器)
- [Python运行时指标](#python运行时指标)

## 自监控指标

这些指标用于监控Exporter本身的运行状态。

### exporter_collector_up

指示每个收集器是否正常工作。

- **类型**: Gauge
- **标签**:
  - `collector`: 收集器名称
  - `account`: 账号名称
- **值**: 1表示正常，0表示异常
- **示例**:
  ```
  exporter_collector_up{account="your_account_name",collector="describeaccountbalance"} 1.0
  ```

### exporter_collector_scrape_duration_seconds

记录每个收集器执行时间的直方图。

- **类型**: Histogram
- **标签**:
  - `collector`: 收集器名称
  - `account`: 账号名称
- **示例**:
  ```
  exporter_collector_scrape_duration_seconds_sum{account="your_account_name",collector="describeaccountbalance"} 0.47456850000071427
  exporter_collector_scrape_duration_seconds_count{account="your_account_name",collector="describeaccountbalance"} 1.0
  ```

### exporter_scrape_errors_total

统计抓取错误总数，按收集器、账号和错误类型分类。

- **类型**: Counter
- **标签**:
  - `collector`: 收集器名称
  - `account`: 账号名称
  - `error_type`: 错误类型 (import_error, unexpected_error, collection_error)
- **示例**:
  ```
  exporter_scrape_errors_total{account="your_account_name",collector="describeaccountbalance",error_type="collection_error"} 1
  ```

## DescribeAccountBalance收集器

用于收集腾讯云账户中的余额信息。

### tencentcloud_billing_account_balance

账户余额信息，包含多种类型的余额。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `balance_type`: 余额类型
    - `balance`: 接口做过变更，为兼容老接口，本字段与RealBalance相同，为当前真实可用余额
    - `real_balance`: 当前真实可用余额
    - `cash_account_balance`: 现金账户余额
    - `income_into_account_balance`: 收益转入账户余额
    - `present_account_balance`: 赞助账户余额
    - `freeze_amount`: 冻结金额
    - `real_credit_balance`: 真实可用信用额度
- **单位**: 分
- **示例**:
  ```
  tencentcloud_billing_account_balance{account="your_account_name",balance_type="real_balance"} 10000.0
  ```

### tencentcloud_billing_account_owe_amount

账户欠费金额。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
- **单位**: 分
- **示例**:
  ```
  tencentcloud_billing_account_owe_amount{account="your_account_name"} 0.0
  ```

### tencentcloud_billing_account_credit_amount

账户信用额度。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
- **单位**: 分
- **示例**:
  ```
  tencentcloud_billing_account_credit_amount{account="your_account_name"} 0.0
  ```

### tencentcloud_billing_account_credit_balance

账户可用信用额度。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
- **单位**: 分
- **示例**:
  ```
  tencentcloud_billing_account_credit_balance{account="your_account_name"} 0.0
  ```

## DescribeCostExplorerSummary收集器

用于收集腾讯云账户的成本分析信息。

### tencentcloud_cost_explorer_project_cost

项目月度成本。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `project`: 项目名称
  - `time`: 时间（格式：yyyy-mm-dd hh:ii:ss）
- **单位**: 元
- **示例**:
  ```
  tencentcloud_cost_explorer_project_cost{account="your_account_name",project="默认项目",time="2024-08-01 00:00:00"} 148.84255091
  ```

### tencentcloud_cost_explorer_project_total_cost

项目总成本。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `project`: 项目名称
- **单位**: 元
- **示例**:
  ```
  tencentcloud_cost_explorer_project_total_cost{account="your_account_name",project="默认项目"} 4224.47740225
  ```

### tencentcloud_cost_explorer_total_cost

账户月度总成本。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `time`: 时间（格式：yyyy-mm-dd hh:ii:ss）
- **单位**: 元
- **示例**:
  ```
  tencentcloud_cost_explorer_total_cost{account="your_account_name",time="2024-08-01 00:00:00"} 432.61
  ```

### tencentcloud_cost_explorer_total_cost_sum

账户总成本。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
- **单位**: 元
- **示例**:
  ```
  tencentcloud_cost_explorer_total_cost_sum{account="your_account_name"} 20525.17959102
  ```

## DescribeInstances收集器

用于收集腾讯云CVM实例信息。

### tencentcloud_cvm_instances_total

CVM实例总数。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `region`: 区域
- **示例**:
  ```
  tencentcloud_cvm_instances_total{account="your_account_name",region="ap-guangzhou"} 1
  ```

### tencentcloud_cvm_instance_state

CVM实例状态。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `region`: 区域
  - `instance_id`: 实例ID
  - `instance_name`: 实例名称
- **值**: 0:已停止, 1:运行中, 2:创建中/启动中/停止中/重启中, 3:销毁中/关机中, 4:隔离中/已隔离
- **示例**:
  ```
  tencentcloud_cvm_instance_state{account="your_account_name",instance_id="ins-kzjqmlr4",instance_name="W海典数据库3",region="ap-guangzhou"} 1.0
  ```

### tencentcloud_cvm_instance_charge_type

CVM实例计费模式。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `region`: 区域
  - `instance_id`: 实例ID
  - `instance_name`: 实例名称
- **值**: 0:未知, 1:包年包月, 2:按量计费, 3:CDH付费
- **示例**:
  ```
  tencentcloud_cvm_instance_charge_type{account="your_account_name",instance_id="ins-kzjqmlr4",instance_name="W海典数据库3",region="ap-guangzhou"} 1.0
  ```

### tencentcloud_cvm_instance_expired_time

CVM实例到期时间。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `region`: 区域
  - `instance_id`: 实例ID
  - `instance_name`: 实例名称
- **值**: Unix时间戳
- **示例**:
  ```
  tencentcloud_cvm_instance_expired_time{account="your_account_name",instance_id="ins-kzjqmlr4",instance_name="W海典数据库3",region="ap-guangzhou"} 1.764403199e+09
  ```

## DescribeDomainNameList收集器

用于收集腾讯云域名信息。

### tencentcloud_domain_total_count

域名总数。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
- **示例**:
  ```
  tencentcloud_domain_total_count{account="your_account_name"} 4
  ```

### tencentcloud_domain_info

域名信息。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `domain_id`: 域名ID
  - `domain_name`: 域名
  - `tld`: 顶级域名
- **值**: 1表示正常，0表示异常
- **示例**:
  ```
  tencentcloud_domain_info{account="your_account_name",domain_id="domain-z5332nyq",domain_name="baiyangwang.net",tld=".net"} 1.0
  ```

### tencentcloud_domain_expiration_time

域名到期时间。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `domain_id`: 域名ID
  - `domain_name`: 域名
- **值**: Unix时间戳
- **示例**:
  ```
  tencentcloud_domain_expiration_time{account="your_account_name",domain_id="domain-z5332nyq",domain_name="baiyangwang.net"} 1.764403199e+09
  ```

## DescribeCertificates收集器

用于收集腾讯云SSL证书信息。

### tencentcloud_ssl_certificates_total

SSL证书总数。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
- **示例**:
  ```
  tencentcloud_ssl_certificates_total{account="your_account_name"} 138
  ```

### tencentcloud_ssl_certificate_info

SSL证书信息。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `certificate_id`: 证书ID
  - `domain`: 域名
  - `status`: 状态（0 = 审核中，1 = 已通过，2 = 审核失败，3 = 已过期等）
- **示例**:
  ```
  tencentcloud_ssl_certificate_info{account="your_account_name",certificate_id="R3tIF5s9",domain="api.exam.doctorpda.cn",status="1"} 1.0
  ```

### tencentcloud_ssl_certificate_expiration_time

SSL证书到期时间。

- **类型**: Gauge
- **标签**:
  - `account`: 账号名称
  - `certificate_id`: 证书ID
  - `domain`: 域名
- **值**: Unix时间戳
- **示例**:
  ```
  tencentcloud_ssl_certificate_expiration_time{account="your_account_name",certificate_id="R3tIF5s9",domain="api.exam.doctorpda.cn"} 1.764403199e+09
  ```

## Python运行时指标

这些是由Prometheus Python客户端库自动暴露的Python运行时指标。

### python_gc_objects_collected_total

垃圾回收期间收集的对象总数。

- **类型**: Counter
- **标签**:
  - `generation`: 代 (0, 1, 2)
- **示例**:
  ```
  python_gc_objects_collected_total{generation="0"} 279.0
  python_gc_objects_collected_total{generation="1"} 314.0
  python_gc_objects_collected_total{generation="2"} 0.0
  ```

### python_gc_objects_uncollectable_total

垃圾回收期间发现的无法回收的对象数量。

- **类型**: Counter
- **标签**:
  - `generation`: 代 (0, 1, 2)
- **示例**:
  ```
  python_gc_objects_uncollectable_total{generation="0"} 0.0
  python_gc_objects_uncollectable_total{generation="1"} 0.0
  python_gc_objects_uncollectable_total{generation="2"} 0.0
  ```

### python_gc_collections_total

各代垃圾回收执行的次数。

- **类型**: Counter
- **标签**:
  - `generation`: 代 (0, 1, 2)
- **示例**:
  ```
  python_gc_collections_total{generation="0"} 131.0
  python_gc_collections_total{generation="1"} 11.0
  python_gc_collections_total{generation="2"} 1.0
  ```

### python_info

Python解释器版本信息。

- **类型**: Gauge
- **标签**:
  - `implementation`: 实现 (如CPython)
  - `major`: 主版本号
  - `minor`: 次版本号
  - `patchlevel`: 补丁级别
  - `version`: 版本
- **示例**:
  ```
  python_info{implementation="CPython",major="3",minor="11",patchlevel="13",version="3.11.13"} 1.0
  ```