using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;

internal static class StartWatermark
{
    [STAThread]
    private static int Main(string[] args)
    {
        bool verify = args.Length == 1 && args[0] == "--verify";
        try
        {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            var start = new ProcessStartInfo
            {
                FileName = Path.Combine(root, "runtime", "python.exe"),
                Arguments = "-I -B -X utf8 \"" + Path.Combine(root, "launcher.py") + "\"" + (verify ? " --verify" : ""),
                WorkingDirectory = root,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardError = true,
                StandardErrorEncoding = Encoding.UTF8
            };
            using (Process process = Process.Start(start))
            {
                string error = process.StandardError.ReadToEnd();
                process.WaitForExit();
                if (!verify && process.ExitCode != 0)
                    MessageBox.Show(String.IsNullOrWhiteSpace(error) ? "启动失败，退出代码：" + process.ExitCode : error,
                        "水印助手", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return process.ExitCode;
            }
        }
        catch (Exception error)
        {
            if (!verify) MessageBox.Show(error.Message, "水印助手", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
