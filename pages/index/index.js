const app = getApp()

Page({
  data: {
    inputText: '',
    charCount: 0,
    isTranslating: false,
    translation: '',
    examples: [],
    errorMsg: '',
    langClass: '',
    langIcon: '❓',
    langText: '检测语言',
    copied: false,
    apiStatus: 'checking',
    apiStatusText: '正在检查API状态...'
  },

  onLoad() {
    this.checkApiStatus()
  },

  onShow() {
    // 每次显示页面时检查API状态
    this.checkApiStatus()
  },

  // 输入框内容变化
  onInputChange(e) {
    const text = e.detail.value
    this.setData({
      inputText: text,
      charCount: text.length
    })
    this.detectLanguage(text)
  },

  // 检测语言
  detectLanguage(text) {
    if (!text.trim()) {
      this.setData({
        langClass: '',
        langIcon: '❓',
        langText: '检测语言'
      })
      return
    }

    // 客户端简单检测
    const hasChinese = /[\u4e00-\u9fff]/.test(text)
    const hasEnglish = /[a-zA-Z]/.test(text)

    if (hasChinese && !hasEnglish) {
      this.setData({
        langClass: 'tag-chinese',
        langIcon: '🇨🇳',
        langText: '中文 → 英文'
      })
    } else if (!hasChinese && hasEnglish) {
      this.setData({
        langClass: 'tag-english',
        langIcon: '🇺🇸',
        langText: '英文 → 中文'
      })
    } else if (hasChinese && hasEnglish) {
      this.setData({
        langClass: 'tag-unknown',
        langIcon: '⚠️',
        langText: '混合语言'
      })
    } else {
      this.setData({
        langClass: 'tag-unknown',
        langIcon: '❓',
        langText: '无法识别'
      })
    }

    // 调用后端API检测（可选，这里主要用客户端检测）
    this.callDetectLanguageApi(text)
  },

  // 调用语言检测API
  callDetectLanguageApi(text) {
    const apiBaseUrl = app.globalData.apiBaseUrl
    wx.request({
      url: `${apiBaseUrl}/api/detect-language`,
      method: 'POST',
      header: {
        'Content-Type': 'application/json'
      },
      data: { text },
      success: (res) => {
        if (res.data.success) {
          const lang = res.data.language
          if (lang === 'chinese') {
            this.setData({
              langClass: 'tag-chinese',
              langIcon: '🇨🇳',
              langText: '中文 → 英文'
            })
          } else if (lang === 'english') {
            this.setData({
              langClass: 'tag-english',
              langIcon: '🇺🇸',
              langText: '英文 → 中文'
            })
          }
        }
      }
    })
  },

  // 翻译
  translate() {
    const text = this.data.inputText.trim()
    
    if (!text) {
      wx.showToast({
        title: '请输入要翻译的文本',
        icon: 'none'
      })
      return
    }

    if (text.length > 500) {
      wx.showToast({
        title: '文本过长，请控制在500字符以内',
        icon: 'none'
      })
      return
    }

    this.setData({
      isTranslating: true,
      errorMsg: '',
      translation: '',
      examples: []
    })

    const apiBaseUrl = app.globalData.apiBaseUrl
    
    wx.request({
      url: `${apiBaseUrl}/api/translate`,
      method: 'POST',
      header: {
        'Content-Type': 'application/json'
      },
      data: { text },
      timeout: 30000,
      success: (res) => {
        if (res.statusCode === 200 && res.data.success) {
          this.setData({
            translation: res.data.translation,
            examples: res.data.examples || []
          })
        } else {
          this.setData({
            errorMsg: res.data.error || '翻译失败，请重试'
          })
        }
      },
      fail: (err) => {
        console.error('翻译请求失败:', err)
        this.setData({
          errorMsg: '网络请求失败，请检查网络连接'
        })
        wx.showToast({
          title: '网络请求失败',
          icon: 'none'
        })
      },
      complete: () => {
        this.setData({
          isTranslating: false
        })
      }
    })
  },

  // 清空输入
  clearInput() {
    this.setData({
      inputText: '',
      charCount: 0,
      translation: '',
      examples: [],
      errorMsg: '',
      langClass: '',
      langIcon: '❓',
      langText: '检测语言'
    })
  },

  // 复制结果
  copyResult() {
    const translation = this.data.translation
    if (!translation) return

    wx.setClipboardData({
      data: translation,
      success: () => {
        this.setData({ copied: true })
        wx.showToast({
          title: '复制成功',
          icon: 'success'
        })
        setTimeout(() => {
          this.setData({ copied: false })
        }, 2000)
      }
    })
  },

  // 检查API状态
  checkApiStatus() {
    const apiBaseUrl = app.globalData.apiBaseUrl
    
    wx.request({
      url: `${apiBaseUrl}/health`,
      method: 'GET',
      timeout: 5000,
      success: (res) => {
        if (res.statusCode === 200 && res.data.api_key_configured) {
          this.setData({
            apiStatus: 'online',
            apiStatusText: 'API已连接'
          })
        } else {
          this.setData({
            apiStatus: 'offline',
            apiStatusText: 'API未配置'
          })
        }
      },
      fail: () => {
        this.setData({
          apiStatus: 'offline',
          apiStatusText: '连接失败'
        })
      }
    })
  }
})
