# 微信小程序 - 智能翻译器

本项目是将原有的 Web 翻译应用改造为微信小程序版本，后端API保持不变。

## 项目结构

```
miniprogram/
├── app.js              # 小程序入口逻辑
├── app.json            # 小程序全局配置
├── app.wxss            # 小程序全局样式
├── sitemap.json        # 站点地图配置
├── pages/
│   └── index/
│       ├── index.wxml  # 翻译页面结构
│       ├── index.wxss  # 翻译页面样式
│       ├── index.js    # 翻译页面逻辑
│       └── index.json  # 页面配置
```

## 快速开始

### 1. 安装依赖

后端需要安装 CORS 支持：

```bash
pip install -r requirements.txt
```

### 2. 配置后端API地址

修改 `miniprogram/app.js` 中的 `apiBaseUrl`：

```javascript
App({
  globalData: {
    // 修改为实际的域名地址
    apiBaseUrl: 'https://mightoon.site/mini-babel'
  }
})
```

### 3. 部署后端

确保后端服务已部署到 Lighthouse 服务器，并且可以通过域名访问：
- API 地址: `https://mightoon.site/mini-babel/api/translate`
- 健康检查: `https://mightoon.site/mini-babel/health`

### 4. 导入小程序

1. 下载并安装 [微信开发者工具](https://developers.weixin.qq.com/miniprogram/dev/devtools/download.html)
2. 打开微信开发者工具，选择"导入项目"
3. 选择 `miniprogram` 文件夹作为项目目录
4. 填写小程序 AppID（如果没有可以先使用测试号）
5. 点击"确定"导入项目

### 5. 配置服务器域名

在微信公众平台中配置服务器域名：
1. 登录 [微信公众平台](https://mp.weixin.qq.com/)
2. 进入"开发" -> "开发管理" -> "开发设置"
3. 在"服务器域名"中添加：
   - request合法域名: `https://mightoon.site`
   - 或 `https://your-domain.com`（替换为实际域名）

### 6. 开发调试

在微信开发者工具中：
- 开启"不校验合法域名"选项可以进行本地开发调试
- 真机调试时需要配置正确的服务器域名

## 功能说明

### 已实现功能

- ✅ 中英文文本输入（最多500字符）
- ✅ 自动语言检测
- ✅ 调用后端API进行翻译
- ✅ 显示翻译结果
- ✅ 显示例句（2个）
- ✅ 复制翻译结果
- ✅ 清空输入
- ✅ API状态检查

### 与Web版本对比

| 功能 | Web版本 | 小程序版本 |
|------|---------|------------|
| 文本输入 | ✅ | ✅ |
| 语言检测 | ✅ | ✅ |
| 翻译功能 | ✅ | ✅ |
| 例句展示 | ✅ | ✅ |
| 复制结果 | ✅ | ✅ |
| 朗读功能 | ✅（浏览器API） | ❌（小程序限制） |
| 键盘快捷键 | ✅ | ❌ |

## 后端变更说明

为了支持小程序跨域请求，后端已添加 CORS 支持：

1. 安装 `flask-cors` 库
2. 在 `main.py` 中启用 CORS：

```python
from flask_cors import CORS

# 启用CORS
CORS(app, resources={
    r"/api/*": {
        "origins": "*",
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})
```

## 发布上线

### 1. 上传代码

在微信开发者工具中：
1. 点击右上角"上传"按钮
2. 填写版本号和项目备注
3. 点击"上传"

### 2. 提交审核

1. 登录微信公众平台
2. 进入"管理" -> "版本管理"
3. 找到开发版本，点击"提交审核"
4. 填写小程序信息和功能介绍
5. 等待审核通过

### 3. 发布上线

审核通过后：
1. 在版本管理中点击"发布"
2. 确认发布信息
3. 小程序正式上线

## 常见问题

### Q: 小程序无法连接后端API？

A: 请检查以下几点：
1. 确认后端服务已部署并正常运行
2. 检查 `app.js` 中的 `apiBaseUrl` 配置是否正确
3. 在微信公众平台配置正确的服务器域名
4. 确保后端已启用 CORS 支持

### Q: 如何在本地测试？

A: 在微信开发者工具中：
1. 打开详情 -> 本地设置
2. 勾选"不校验合法域名、web-view（业务域名）、TLS版本以及HTTPS证书"
3. 确保后端服务在本地或可通过网络访问

### Q: 支持哪些语言翻译？

A: 目前支持中文和英文之间的互译，会自动检测输入语言。

## 技术栈

- **前端**: 微信小程序原生框架
- **后端**: Flask + Flask-CORS
- **API**: DeepSeek AI 翻译接口

## 注意事项

1. 小程序要求后端API必须使用 HTTPS
2. 需要在微信公众平台配置服务器域名
3. 小程序没有浏览器环境下的 `speechSynthesis` API，因此朗读功能暂未实现
4. 建议对API进行适当的限流和鉴权，防止滥用
