# 水印助手

水印助手是一款在 Windows 本地运行的便携工具，可为图片和多页 PDF 添加文字或透明 PNG 水印。导入、逐页调整、预览和导出都在同一个窗口内完成。

## 下载与启动

打开 [GitHub Releases](https://github.com/Jackoem/WatermarkTool-/releases)，在所需版本的 **Assets** 中下载 `WatermarkTool-年月日-v版本号-Windows.zip`。完整解压后，双击 `水印助手-年月日-v版本号.exe`。便携包已内置 Python，窗口使用 Microsoft Edge WebView2 Runtime。若启动时提示缺少 WebView2，可从 [Microsoft 官网](https://developer.microsoft.com/microsoft-edge/webview2/) 获取。

## 使用方法

1. **导入文件。** 点击「打开文件」或把图片、PDF 拖进窗口。也可在 Windows 文件资源管理器中复制文件，再切回来按 `Ctrl+V`。在左侧文件下拉框和缩略图列表中切换文件与页面。
2. **设置水印。** 在右侧切换文字或 PNG 图片水印。文字可调整字体、不透明度、字号、角度与排列。PNG 可调整不透明度、大小、旋转和位置，也可以直接在预览中拖动，移出页面后仍可调回。编辑可用 `Ctrl+Z` 撤销、`Ctrl+Y` 恢复。
3. **逐页检查。** 页面默认加入水印同步。取消当前页的「加入水印同步」后，可以独立编辑该页。滚轮缩放预览，「抓手」平移，「原图对比」查看原页面。
4. **导出文件。** 在底部选择图片或 PDF 格式、页范围和尺寸，点击「导出」并选择保存位置。导出 PDF 时，可选择当前页或当前文件的全部页。

### 新版界面

工具栏右侧的「新版界面」开关可在两种外观间切换。下图从左到右分别是文件与页面、预览和水印设置，导出区在底部。

![水印助手新版界面，展示页面缩略图、预览、文字水印设置与底部导出区](modern-ui.png)

### 经典界面

关闭「新版界面」开关即可返回经典界面，当前文件与编辑状态会保留。

![水印助手经典界面，展示 PNG 图片水印控件及同页导出区](classic-ui.png)

## 正式版本

- 版本标识采用 `YYYYMMDD-v主版本.次版本.修订号`。日期为正式发布日。兼容性破坏递增主版本，兼容的新功能递增次版本，缺陷修复递增修订号。
- 每次正式发布更新 [`VERSION`](VERSION)，为对应提交创建同名 Git 标签和 GitHub Release，并附上该版本的 Windows ZIP。历史安装包可从 [Releases](https://github.com/Jackoem/WatermarkTool-/releases) 按版本下载。
- `20261201-v1.0.0` 为首个正式版，包含原生高 DPI 支持和经典／新版界面切换。

## 从源码构建

在 Windows 上准备 Python 3.14、Node.js 和 npm、.NET Framework C# 编译器，以及架构匹配的 WebView2 SDK DLL。将环境变量 `WATERMARK_WEBVIEW2_SDK` 指向包含 `Microsoft.Web.WebView2.Core.dll`、`Microsoft.Web.WebView2.WinForms.dll` 和 `WebView2Loader.dll` 的目录，然后在仓库根目录运行。

```powershell
npm install --omit=optional
python build.py
```

构建脚本读取 `VERSION`，验证启动程序，并将 Windows ZIP 写到仓库上一级目录。
