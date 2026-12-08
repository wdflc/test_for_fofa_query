# FOFA 查询语法参考

只使用本文件列出的字段；不确定的字段名不要臆造，改用可确认的指纹字段，或判定为不能转换。

## 基本形式

`字段="值"`，多个条件用逻辑运算符组合：

```text
app="gitlab"
title="后台管理"
ip="1.2.3.4"
port="443"
```

## 常用字段

| 字段 | 含义 | 示例 |
| --- | --- | --- |
| ip | IP 或 IP 段 | `ip="1.2.3.4"`、`ip="1.2.3.0/24"` |
| port | 端口（单值） | `port="6379"` |
| host | 主机名 / URL 中的域名 | `host="www.example.com"` |
| domain | 根域名 | `domain="example.com"` |
| title | 网页标题 | `title="登录"` |
| body | 网页正文 / 源码 | `body="phpinfo"` |
| header | HTTP 响应头 | `header="jboss"` |
| cert | 证书内容 | `cert="example.com"` |
| cert.subject | 证书主题 | `cert.subject="example.com"` |
| cert.issuer | 证书颁发者 | `cert.issuer="Let's Encrypt"` |
| app | FOFA 应用指纹规则 | `app="gitlab"` |
| server | 服务软件 | `server="nginx"` |
| protocol | 协议 | `protocol="https"` |
| os | 操作系统 | `os="Linux"` |
| status_code | HTTP 状态码 | `status_code="200"` |
| country | 国家/地区代码 | `country="CN"` |
| region | 省份 | `region="Beijing"` |
| city | 城市 | `city="Beijing"` |
| org | 组织 | `org="Example Inc"` |
| isp | 运营商 | `isp="China Telecom"` |
| icon_hash | favicon 图标 hash | `icon_hash="-247388890"` |
| is_domain | 是否为域名资产 | `is_domain=true` |
| is_ipv6 | 是否为 IPv6 资产 | `is_ipv6=true` |
| after | 收录时间下限 | `after="2023-01-01"` |
| before | 收录时间上限 | `before="2024-01-01"` |

## 运算符

| 运算符 | 含义 | 示例 |
| --- | --- | --- |
| `=` | 模糊 / 包含匹配 | `title="管理"` |
| `==` | 精确匹配 | `title=="Login"` |
| `!=` | 不等于 | `app!="gitlab"` |
| `&&` | 与 | `app="gitlab" && country="CN"` |
| `\|\|` | 或 | `port="80" \|\| port="443"` |
| `()` | 分组 | `(port="80" \|\| port="443") && country="CN"` |

优先级：`()` > `&&` > `||`。不确定时显式加括号。

## 组合示例

```text
app="gitlab" && country="CN"
(app="jenkins" || app="gitlab") && country="CN"
title="后台" && port="443"
domain="example.com" && after="2024-01-01"
ip="1.2.3.0/24" && port="22"
```

## 限制

- 端口必须是 1–65535 的整数；超出范围属于非法需求。
- 端口字段按单值匹配；多端口用 `||` 连接；不支持端口区间。
- 不支持任意正则、地理半径、漏洞验证/利用、主动扫描。
- 时间字段格式为 `YYYY-MM-DD`。
- 字符串值用英文双引号；写入 JSON 时转义为 `\"`。
- 值内部可以包含中文，但语法符号必须是英文。
- 字段名使用小写英文。
- `app` 规则名以 FOFA 官方指纹为准；不确定时改用 `title` / `body` / `header` 等可确认字段。
