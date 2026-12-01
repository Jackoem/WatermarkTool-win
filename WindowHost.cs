using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.7.2")]

internal sealed class WindowHost : Form
{
    private static readonly Color TitleBlue = Color.FromArgb(8, 8, 120);
    private readonly WebView2 view = new WebView2 { Dock = DockStyle.Fill };
    private readonly Uri startUrl;
    private readonly string profilePath;
    private readonly bool smokeTest;
    private int exitCode;

    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(IntPtr window, int attribute, ref int value, int size);

    private WindowHost(Uri url, string profile, bool smokeTest)
    {
        startUrl = url;
        profilePath = profile;
        this.smokeTest = smokeTest;
        Text = "水印助手";
        StartPosition = FormStartPosition.CenterScreen;
        AutoScaleDimensions = new SizeF(96f, 96f);
        AutoScaleMode = AutoScaleMode.Dpi;
        Size = new Size(1240, 880);
        MinimumSize = new Size(570, 460);
        BackColor = Color.FromArgb(195, 195, 195);
        Controls.Add(view);
        Shown += LoadWorkspace;
    }

    protected override void OnLoad(EventArgs e)
    {
        var workArea = Screen.FromHandle(Handle).WorkingArea;
        MinimumSize = new Size(Math.Min(MinimumSize.Width, workArea.Width),
            Math.Min(MinimumSize.Height, workArea.Height));
        var size = new Size(Math.Min(Width, workArea.Width), Math.Min(Height, workArea.Height));
        Bounds = new Rectangle(workArea.Left + (workArea.Width - size.Width) / 2,
            workArea.Top + (workArea.Height - size.Height) / 2, size.Width, size.Height);
        base.OnLoad(e);
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        int caption = ColorTranslator.ToWin32(TitleBlue);
        int text = ColorTranslator.ToWin32(Color.White);
        int darkCaption = 1;
        DwmSetWindowAttribute(Handle, 20, ref darkCaption, sizeof(int));
        int result = DwmSetWindowAttribute(Handle, 35, ref caption, sizeof(int));
        DwmSetWindowAttribute(Handle, 36, ref text, sizeof(int));
        if (smokeTest && result != 0) exitCode = 2;
    }

    private async void LoadWorkspace(object sender, EventArgs e)
    {
        try
        {
            var environment = await CoreWebView2Environment.CreateAsync(null, profilePath);
            if (IsDisposed) return;
            await view.EnsureCoreWebView2Async(environment);
            if (IsDisposed) return;
            var browser = view.CoreWebView2;
            browser.NewWindowRequested += (s, args) => args.Handled = true;
            browser.NavigationStarting += (s, args) =>
            {
                if (args.Uri != startUrl.AbsoluteUri) args.Cancel = true;
            };
            browser.DownloadStarting += ChooseDownloadLocation;
            if (smokeTest)
            {
                browser.NavigationCompleted += async (s, args) =>
                {
                    if (!args.IsSuccess ||
                        await browser.ExecuteScriptAsync("document.querySelectorAll('#thumbs figure').length") != "3")
                        exitCode = 3;
                    Close();
                };
            }
            view.Source = startUrl;
        }
        catch (Exception error)
        {
            if (IsDisposed) return;
            exitCode = 4;
            File.WriteAllText(Path.Combine(profilePath, "startup-error.txt"),
                "无法启动内置网页组件。请检查 Microsoft Edge WebView2 是否可用。\n\n" + error.Message);
            Close();
        }
    }

    private void ChooseDownloadLocation(object sender, CoreWebView2DownloadStartingEventArgs e)
    {
        e.Handled = true;
        var pending = e.GetDeferral();
        BeginInvoke(new Action(() =>
        {
            try
            {
                using (var dialog = new SaveFileDialog())
                {
                    dialog.FileName = Path.GetFileName(e.ResultFilePath);
                    dialog.Filter = "所有文件|*.*";
                    dialog.AddExtension = false;
                    if (dialog.ShowDialog(this) == DialogResult.OK)
                        e.ResultFilePath = dialog.FileName;
                    else
                        e.Cancel = true;
                }
            }
            finally
            {
                pending.Complete();
            }
        }));
    }

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--verify")
        {
            try
            {
                return String.IsNullOrEmpty(CoreWebView2Environment.GetAvailableBrowserVersionString()) ? 1 : 0;
            }
            catch (Exception) { return 1; }
        }
        bool smokeTest = args.Length == 3 && args[2] == "--verify-window";
        Uri url;
        if ((!smokeTest && args.Length != 2) || !Uri.TryCreate(args[0], UriKind.Absolute, out url)
            || url.Scheme != "http" || url.Host != "127.0.0.1") return 1;
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using (var window = new WindowHost(url, args[1], smokeTest))
        {
            Application.Run(window);
            return window.exitCode;
        }
    }
}
