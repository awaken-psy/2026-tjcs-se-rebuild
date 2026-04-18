# 阿里云短信服务配置指南

本文档详细说明如何配置和使用阿里云短信服务。

## 📋 目录

1. [准备工作](#准备工作)
2. [配置阿里云](#配置阿里云)
3. [配置项目](#配置项目)
4. [安装依赖](#安装依赖)
5. [测试验证](#测试验证)
6. [常见问题](#常见问题)

---

## 准备工作

### 1. 注册阿里云账号

1. 访问阿里云官网：https://www.aliyun.com/
2. 注册新账号或登录现有账号
3. 完成实名认证（个人或企业）

### 2. 开通短信服务

1. 搜索"短信服务"或访问：https://www.aliyun.com/product/sms
2. 点击"立即开通"
3. 阅读并同意服务协议
4. 开通后进入短信服务控制台：https://dysms.console.aliyun.com/

---

## 配置阿里云

### 步骤 1：创建 AccessKey

#### 方式 A：创建 AccessKey（简单快速）

1. 访问：https://ram.console.aliyun.com/manage/ak
2. 点击"创建 AccessKey"
3. 验证身份（手机或邮箱）
4. 记录生成的：
   - **AccessKey ID**
   - **AccessKey Secret** ⚠️ 只显示一次，务必保存！

#### 方式 B：创建 RAM 用户（推荐，更安全）

1. 进入 RAM 控制台：https://ram.console.aliyun.com/users
2. 点击"创建用户"
3. 填写信息：
   - 登录名称：例如 `timecapsule-sms`
   - 显示名称：例如 "时光胶囊短信服务"
   - 访问方式：勾选"编程访问"
4. 点击确定后，记录生成的 AccessKey ID 和 Secret

**为 RAM 用户授权：**

1. 点击刚创建的用户
2. 选择"权限管理" → "添加权限"
3. 搜索并添加权限：`AliyunDysmsFullAccess`
   - 这表示对短信服务拥有完全控制权限
4. 点击确定

---

### 步骤 2：创建短信签名

**位置：** 短信服务控制台 → 国内消息 → 签名管理 → 添加签名

#### 必填信息说明

| 字段 | 说明 | 示例 |
|------|------|------|
| 签名名称 | 发送短信时显示的名称 | "时光胶囊" 或 "时光胶囊校园" |
| 签名来源 | 选择适用场景 | 根据你的账号类型选择"企业"或"个人" |
| 适用场景 | 选择使用场景 | 选择"验证码" |
| 证明材料 | 上传相关证明文件 | 企业：营业执照；个人：身份证 |

#### 签名规则

- 签名名称不能包含特殊字符
- 长度限制：2-12 个字符
- 不能是纯数字或纯字母
- 需要包含品牌或产品名称

#### 审核时间

- 企业签名：通常 1-2 个工作日
- 个人签名：通常几小时内

**审核通过后记录下签名名称**（例如："时光胶囊"）

---

### 步骤 3：创建短信模板

**位置：** 短信服务控制台 → 国内消息 → 模板管理 → 添加模板

#### 推荐模板内容

```
验证码${code}，您正在注册时光胶囊账号，5分钟内有效。
```

或者更简洁版本：

```
您的验证码是${code}，5分钟内有效。
```

#### 必填信息说明

| 字段 | 说明 | 推荐值 |
|------|------|--------|
| 模板类型 | 选择 | 验证码 |
| 模板名称 | 自定义名称 | "注册验证码" |
| 模板内容 | 短信内容 | "验证码${code}，您正在注册时光胶囊账号，5分钟内有效。" |
| 适用场景 | 选择 | 注册/登录 |
| 变量说明 | 说明变量用途 | code：验证码变量 |

#### 模板规则

- 必须包含变量 `${code}`
- 变量只能使用 ${code}
- 模板内容不能包含营销词语
- 长度限制：1-500 个字符

#### 审核时间

通常 1-2 个工作日

**审核通过后记录下模板代码**（例如：`SMS_123456789`）

---

### 步骤 4：测试发送

在阿里云控制台可以测试发送短信：

1. 进入短信服务控制台
2. 点击"发送测试"
3. 填写：
   - 接收手机号
   - 选择你创建的签名
   - 选择你创建的模板
   - 输入测试验证码（例如：123456）
4. 发送并确认手机收到短信

---

## 配置项目

### 步骤 1：安装依赖

在项目根目录（`backend` 目录下）运行：

```bash
pip install alibabacloud-dysmsapi20170525
```

或者直接安装所有依赖：

```bash
pip install -e .
```

### 步骤 2：配置环境变量

创建或编辑 `backend/.env` 文件，添加以下配置：

```bash
# SMS Provider: "mock" for development, "alibaba" for production
SMS_PROVIDER=alibaba

# Alibaba Cloud SMS Configuration
ALIBABA_SMS_ACCESS_KEY=你的AccessKey_ID
ALIBABA_SMS_ACCESS_SECRET=你的AccessKey_Secret
ALIBABA_SMS_SIGN_NAME=你的短信签名名称
ALIBABA_SMS_TEMPLATE_CODE=你的短信模板代码
```

**配置说明：**

| 变量名 | 说明 | 获取方式 |
|--------|------|----------|
| `SMS_PROVIDER` | 短信服务提供商 | 设置为 `alibaba` |
| `ALIBABA_SMS_ACCESS_KEY` | 阿里云 AccessKey ID | 从 RAM 控制台获取 |
| `ALIBABA_SMS_ACCESS_SECRET` | 阿里云 AccessKey Secret | 从 RAM 控制台获取 |
| `ALIBABA_SMS_SIGN_NAME` | 短信签名名称 | 签名审核通过后的名称 |
| `ALIBABA_SMS_TEMPLATE_CODE` | 短信模板代码 | 模板审核通过后的代码 |

### 步骤 3：重启后端服务

```bash
# 如果使用 Docker
docker-compose restart backend

# 或者本地运行
cd backend
uvicorn app.main:app --reload
```

---

## 安装依赖

### 使用 pip 安装

```bash
pip install alibabacloud-dysmsapi20170525
```

### 使用项目依赖安装

后端项目的 `pyproject.toml` 已经包含了该依赖：

```toml
dependencies = [
    # ... 其他依赖
    "alibabacloud-dysmsapi20170525>=3.0.0,<4.0.0",
]
```

直接安装项目即可：

```bash
pip install -e .
```

---

## 测试验证

### 方式 1：通过 API 测试

使用 Postman 或 curl 测试发送验证码：

```bash
curl -X POST http://localhost:8000/api/v1/auth/sms-code \
  -H "Content-Type: application/json" \
  -d '{"phone": "17676523302"}'
```

**预期响应：**
```json
{
  "detail": "Verification code sent",
  "code": "SMS_SENT"
}
```

同时检查你的手机是否收到验证码短信。

### 方式 2：通过前端测试

1. 打开前端应用
2. 进入注册页面
3. 切换到"手机注册"
4. 输入你的手机号
5. 点击"获取验证码"
6. 检查手机收到的验证码
7. 输入验证码并完成注册

### 方式 3：查看后端日志

后端会输出日志显示发送的验证码：

```
[SMS] Verification code sent to 17676523302: 123456
```

如果发送失败，会显示错误信息：

```
[SMS Error] Failed to send SMS to 17676523302: [错误详情]
[SMS] You can use this code for testing: 123456
```

---

## 常见问题

### Q1: 如何切换回 Mock 模式？

修改 `.env` 文件：

```bash
SMS_PROVIDER=mock
```

重启后端服务即可。

### Q2: 验证码是多少位数字？

后端生成的是 **6 位数字**，范围：100000-999999。

### Q3: 验证码有效期多久？

**5 分钟（300 秒）**。过期后需要重新获取。

### Q4: 短信发送失败怎么办？

1. 检查后端日志查看错误信息
2. 确认 AccessKey 和 Secret 是否正确
3. 确认签名和模板是否已审核通过
4. 检查账户余额（阿里云短信按条收费）
5. 确认手机号格式正确（11 位数字）

### Q5: 如何查看短信发送记录？

在阿里云控制台查看：

1. 进入短信服务控制台
2. 点击"业务统计" → "发送记录查询"
3. 可以查看发送状态、失败原因等

### Q6: 生产环境注意事项

1. **不要提交 AccessKey 到代码仓库**
2. **定期轮换 AccessKey**
3. **使用 RAM 用户而非主账号**
4. **设置访问控制限制**
5. **监控发送量和费用**
6. **实施发送频率限制**（防止被恶意刷短信）

### Q7: 短信费用如何计算？

阿里云短信按条收费，价格因套餐而异：

- 验证码短信：约 ¥0.045/条（国内）
- 可以购买套餐包获得折扣

详细价格请查看：https://www.aliyun.com/price/product#/sms/detail

---

## 开发 vs 生产环境

### 开发环境（Mock 模式）

```bash
SMS_PROVIDER=mock
```

- 验证码固定为 `123456`
- 不消耗短信配额
- 不产生费用
- 适合开发测试

### 生产环境（阿里云模式）

```bash
SMS_PROVIDER=alibaba
```

- 发送真实短信到用户手机
- 按条收费
- 需要配置正确的 AccessKey
- 需要签名和模板审核通过

---

## 安全建议

1. **环境变量管理**
   - 使用 `.env` 文件存储敏感配置
   - 将 `.env` 添加到 `.gitignore`
   - 不要提交到版本控制

2. **AccessKey 安全**
   - 使用 RAM 用户而非主账号
   - 定期轮换 AccessKey
   - 设置 IP 白名单（可选）

3. **发送限制**
   - 实施单个手机号发送频率限制
   - 实施每日发送量限制
   - 添加防刷机制

4. **监控告警**
   - 监控短信发送量异常
   - 监控发送失败率
   - 监控账户余额

---

## 参考资料

- 阿里云短信服务文档：https://help.aliyun.com/product/44282.html
- 阿里云 SDK 文档：https://help.aliyun.com/document_detail/215345.html
- Python SDK 仓库：https://github.com/aliyun/alibabacloud-python-sdk

---

**文档版本:** v1.0
**创建日期:** 2026-04-17
**最后更新:** 2026-04-17
