// QuantEvo.exe: one window over the local workspace. It owns the server processes (job object),
// keeps running work alive in the tray, and tears everything down on exit.
// Written for the C# 5 compiler that ships with Windows' .NET Framework.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace QuantEvo
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            bool first;
            string home = Environment.GetEnvironmentVariable("QUANTEVO_HOME");
            if (string.IsNullOrEmpty(home))
                home = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "QuantEvo");
            string key = "QuantEvo-" + home.ToLowerInvariant().GetHashCode().ToString("x8");
            using (var mutex = new Mutex(true, key, out first))
            using (var show = new EventWaitHandle(false, EventResetMode.AutoReset, key + "-show"))
            {
                if (!first) { show.Set(); return; }
                Directory.CreateDirectory(home);
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new MainForm(home, show));
            }
        }
    }

    sealed class MainForm : Form
    {
        readonly string home;
        readonly string root = AppDomain.CurrentDomain.BaseDirectory;
        readonly WebView2 view = new WebView2();
        readonly Label status = new Label();
        readonly NotifyIcon tray = new NotifyIcon();
        readonly System.Windows.Forms.Timer poll = new System.Windows.Forms.Timer();
        Process server;
        IntPtr job;
        Uri appUrl;
        string cookie = "";
        bool quitting;
        bool wasBusy;
        int restarts;

        public MainForm(string home, EventWaitHandle show)
        {
            this.home = home;
            Text = "QuantEvo";
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            AutoScaleMode = AutoScaleMode.Dpi;
            MinimumSize = new Size(900, 600);
            BackColor = Color.White;
            RestoreBounds_();

            status.Dock = DockStyle.Fill;
            status.TextAlign = ContentAlignment.MiddleCenter;
            status.Font = new Font("Microsoft YaHei UI", 11f);
            status.ForeColor = Color.FromArgb(82, 82, 91);
            status.Text = "QuantEvo 正在启动…";
            view.Dock = DockStyle.Fill;
            view.Visible = false;
            Controls.Add(view);
            Controls.Add(status);

            tray.Icon = Icon;
            tray.Text = "QuantEvo";
            var menu = new ContextMenuStrip();
            menu.Items.Add("打开 QuantEvo", null, delegate { Reveal(); });
            menu.Items.Add("打开日志文件夹", null, delegate { Process.Start("explorer.exe", "\"" + Path.Combine(home, "logs") + "\""); });
            menu.Items.Add("退出", null, delegate { Reveal(); Close(); });
            tray.ContextMenuStrip = menu;
            tray.DoubleClick += delegate { Reveal(); };
            tray.Visible = true;

            poll.Interval = 5000;
            poll.Tick += delegate { CheckBusy(); };

            var waiter = new Thread(() => { while (show.WaitOne()) { if (!IsDisposed && IsHandleCreated) BeginInvoke((Action)Reveal); } });
            waiter.IsBackground = true;
            // A launching script may pass "minimised" or "hidden"; the window must still appear.
            Shown += delegate
            {
                BeginInvoke((Action)(() => { Native.ShowWindow(Handle, 9); Activate(); }));
                waiter.Start();
                StartServer();
            };
            FormClosing += OnClosing;
        }

        void Reveal()
        {
            Show();
            if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
            Activate();
        }

        void StartServer()
        {
            string node = Path.Combine(root, "node", "node.exe");
            string script = Path.Combine(root, "start.mjs");
            if (!File.Exists(node) || !File.Exists(script)) { Fail("安装不完整：缺少 node\\node.exe 或 start.mjs。请重新安装。"); return; }
            var info = new ProcessStartInfo(node, "\"" + script + "\"")
            {
                WorkingDirectory = root,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardInput = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8,
            };
            info.EnvironmentVariables["QUANTEVO_HOME"] = home;
            server = new Process { StartInfo = info, EnableRaisingEvents = true };
            Process mine = server;
            server.OutputDataReceived += (s, e) => { if (e.Data != null && !IsDisposed) BeginInvoke((Action)(() => OnLine(e.Data))); };
            server.ErrorDataReceived += delegate { };
            server.Exited += delegate { if (!quitting && !IsDisposed) BeginInvoke((Action)(() => OnServerExit(mine))); };
            server.Start();
            job = Native.KillOnCloseJob(server.Handle);
            server.BeginOutputReadLine();
            server.BeginErrorReadLine();
        }

        void OnServerExit(Process exited)
        {
            if (exited != server) return;
            poll.Stop();
            CloseJob();
            if (++restarts <= 2) { status.Text = "本地服务中断，正在重新启动…"; status.Visible = true; view.Visible = false; StartServer(); }
            else Fail("本地服务反复退出。请查看日志文件夹里的 desktop.log。");
        }

        async void OnLine(string line)
        {
            if (line.StartsWith("QUANTEVO_ERROR ")) { Fail(line.Substring(15)); return; }
            if (!line.StartsWith("QUANTEVO_URL ")) return;
            appUrl = new Uri(line.Substring(13).Trim());
            var match = Regex.Match(appUrl.Query, "qe=([0-9a-f]+)");
            cookie = match.Success ? "qe_access=" + match.Groups[1].Value : "";
            try
            {
                if (view.CoreWebView2 == null)
                {
                    var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(home, "webview"));
                    await view.EnsureCoreWebView2Async(env);
                    var core = view.CoreWebView2;
                    core.Settings.IsStatusBarEnabled = false;
                    core.Settings.AreDevToolsEnabled = false;
                    core.NewWindowRequested += (s, e) => { e.Handled = true; OpenExternal(e.Uri); };
                    core.NavigationStarting += (s, e) =>
                    {
                        Uri target;
                        if (Uri.TryCreate(e.Uri, UriKind.Absolute, out target) && target.Host != "127.0.0.1" && target.Scheme != "data")
                        {
                            e.Cancel = true;
                            OpenExternal(e.Uri);
                        }
                    };
                    core.NavigationCompleted += (s, e) => { if (e.IsSuccess) { view.Visible = true; status.Visible = false; } };
                }
                view.CoreWebView2.Navigate(appUrl.ToString());
                poll.Start();
            }
            catch (Exception error)
            {
                Fail("无法创建窗口内核（Microsoft Edge WebView2）：" + error.Message);
            }
        }

        static void OpenExternal(string url)
        {
            if (url.StartsWith("https://") || url.StartsWith("http://")) Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
        }

        void Fail(string message)
        {
            view.Visible = false;
            status.Visible = true;
            status.Text = message;
        }

        string Get(string path)
        {
            if (appUrl == null) return "";
            try
            {
                var request = (HttpWebRequest)WebRequest.Create(appUrl.GetLeftPart(UriPartial.Authority) + path);
                request.Proxy = null;
                request.Timeout = 2500;
                request.Headers["Cookie"] = cookie;
                using (var response = request.GetResponse())
                using (var reader = new StreamReader(response.GetResponseStream(), Encoding.UTF8))
                    return reader.ReadToEnd();
            }
            catch (WebException) { return ""; }
        }

        bool Busy()
        {
            return Regex.IsMatch(Get("/api/agent/running"), "\"runningSessionIds\":\\[\"") ||
                   Regex.IsMatch(Get("/api/quant/runs?stage=personal"), "\"(code|status)\":\\s*\"(running|queued|pausing)\"");
        }

        void CheckBusy()
        {
            bool busy = Busy();
            if (wasBusy && !busy && (!Visible || WindowState == FormWindowState.Minimized || Form.ActiveForm != this))
                tray.ShowBalloonTip(6000, "QuantEvo", "研究任务已结束，点击查看。", ToolTipIcon.Info);
            wasBusy = busy;
        }

        void OnClosing(object sender, FormClosingEventArgs e)
        {
            if (e.CloseReason == CloseReason.UserClosing && server != null && !server.HasExited && Busy())
            {
                var answer = MessageBox.Show(this,
                    "还有研究任务在运行。\n\n是：收到托盘，继续在后台运行\n否：停止任务并退出（已完成的结果会保留）\n取消：返回",
                    "QuantEvo", MessageBoxButtons.YesNoCancel, MessageBoxIcon.Question);
                if (answer != DialogResult.No)
                {
                    e.Cancel = true;
                    if (answer == DialogResult.Yes) { Hide(); tray.ShowBalloonTip(4000, "QuantEvo", "仍在后台运行。双击托盘图标返回。", ToolTipIcon.Info); }
                    return;
                }
            }
            quitting = true;
            SaveBounds();
            poll.Stop();
            tray.Visible = false;
            if (server != null && !server.HasExited)
            {
                try { server.StandardInput.Close(); server.WaitForExit(4000); }
                catch (InvalidOperationException) { }
                catch (IOException) { }
            }
            CloseJob();
        }

        void CloseJob()
        {
            if (job != IntPtr.Zero) { Native.CloseHandle(job); job = IntPtr.Zero; }
        }

        void RestoreBounds_()
        {
            var area = Screen.PrimaryScreen.WorkingArea;
            Size = new Size(Math.Min(1440, area.Width), Math.Min(920, area.Height));
            StartPosition = FormStartPosition.CenterScreen;
            try
            {
                string[] p = File.ReadAllText(Path.Combine(home, "window.txt")).Split(',');
                var r = new Rectangle(int.Parse(p[0]), int.Parse(p[1]), int.Parse(p[2]), int.Parse(p[3]));
                if (Screen.FromRectangle(r).WorkingArea.IntersectsWith(r)) { StartPosition = FormStartPosition.Manual; Bounds = r; }
                if (p[4] == "max") WindowState = FormWindowState.Maximized;
            }
            catch (IOException) { }
            catch (FormatException) { }
            catch (IndexOutOfRangeException) { }
        }

        void SaveBounds()
        {
            var r = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds;
            File.WriteAllText(Path.Combine(home, "window.txt"),
                string.Join(",", r.X, r.Y, r.Width, r.Height, WindowState == FormWindowState.Maximized ? "max" : "normal"));
        }
    }

    static class Native
    {
        [StructLayout(LayoutKind.Sequential)]
        struct BasicLimits
        {
            public long PerProcessUserTimeLimit, PerJobUserTimeLimit;
            public uint LimitFlags;
            public UIntPtr MinimumWorkingSetSize, MaximumWorkingSetSize;
            public uint ActiveProcessLimit;
            public UIntPtr Affinity;
            public uint PriorityClass, SchedulingClass;
        }

        [StructLayout(LayoutKind.Sequential)]
        struct ExtendedLimits
        {
            public BasicLimits Basic;
            public ulong R1, R2, R3, R4, R5, R6;
            public UIntPtr ProcessMemoryLimit, JobMemoryLimit, PeakProcessMemoryUsed, PeakJobMemoryUsed;
        }

        [DllImport("user32.dll")]
        public static extern bool ShowWindow(IntPtr window, int command);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        static extern IntPtr CreateJobObject(IntPtr attributes, string name);
        [DllImport("kernel32.dll")]
        static extern bool SetInformationJobObject(IntPtr job, int infoClass, ref ExtendedLimits info, int length);
        [DllImport("kernel32.dll")]
        static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
        [DllImport("kernel32.dll")]
        public static extern bool CloseHandle(IntPtr handle);

        public static IntPtr KillOnCloseJob(IntPtr process)
        {
            IntPtr job = CreateJobObject(IntPtr.Zero, null);
            var limits = new ExtendedLimits();
            limits.Basic.LimitFlags = 0x2000; // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            SetInformationJobObject(job, 9, ref limits, Marshal.SizeOf(typeof(ExtendedLimits)));
            AssignProcessToJobObject(job, process);
            return job;
        }
    }
}
