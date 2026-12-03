// Windows PowerShell 5.1/.NET Framework; no installed dependency.
using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Threading;
using System.Security.Principal;

namespace NexusFirstAccessV1 {
    public static class Desktop {
        [DllImport("user32.dll",SetLastError=true)]
        private static extern IntPtr OpenInputDesktop(uint flags,bool inherit,uint access);
        [DllImport("user32.dll")]
        private static extern bool CloseDesktop(IntPtr desktop);
        public static bool Available() {
            if(!Environment.UserInteractive || Process.GetCurrentProcess().SessionId==0) return false;
            IntPtr h=OpenInputDesktop(0,false,1); // Read objects; never switch desktops.
            if(h==IntPtr.Zero) return false;
            CloseDesktop(h); return true;
        }
    }
    // Geometry/colors transcribed from the bundled, hash-bound canonical SVG;
    // native vector painting avoids another raster/logo or rendering dependency.
    public sealed class Mark : Control {
        protected override void OnPaint(PaintEventArgs e) {
            e.Graphics.SmoothingMode=SmoothingMode.AntiAlias;
            e.Graphics.ScaleTransform(Width/64f,Height/64f);
            using(GraphicsPath path=new GraphicsPath())
            using(SolidBrush navy=new SolidBrush(ColorTranslator.FromHtml("#193B56")))
            using(SolidBrush teal=new SolidBrush(ColorTranslator.FromHtml("#398B83")))
            using(Pen pen=new Pen(Color.White,2.4f)) {
                path.AddArc(0,0,28,28,180,90);path.AddArc(36,0,28,28,270,90);
                path.AddArc(36,36,28,28,0,90);path.AddArc(0,36,28,28,90,90);
                path.CloseFigure(); e.Graphics.FillPath(navy,path);
                pen.StartCap=pen.EndCap=LineCap.Round;pen.LineJoin=LineJoin.Round;
                e.Graphics.DrawLines(pen,new[]{new Point(17,17),new Point(32,32),new Point(47,17)});
                e.Graphics.DrawLines(pen,new[]{new Point(17,47),new Point(32,32),new Point(47,47)});
                foreach(Point p in new[]{new Point(17,17),new Point(47,17),new Point(17,47),new Point(47,47)}) {
                    e.Graphics.FillEllipse(navy,p.X-5,p.Y-5,10,10);
                    e.Graphics.DrawEllipse(pen,p.X-5,p.Y-5,10,10);
                }
                e.Graphics.FillEllipse(teal,25.5f,25.5f,13,13);
                e.Graphics.DrawEllipse(pen,25.5f,25.5f,13,13);
            }
        }
    }
    public sealed class CodeBox : TextBox {
        public int BlockedTransfers { get; private set; }
        public CodeBox() {
            ReadOnly=true; ShortcutsEnabled=false; UseSystemPasswordChar=true;
            ContextMenuStrip=new ContextMenuStrip();
            AccessibleName="One-time sign-in code; manual entry only";
        }
        public bool IsTransfer(int msg) {
            // Deny before base/native processing: COPY, CUT, PASTE,
            // CONTEXTMENU. No native clipboard operation reaches base.
            return msg==0x301 || msg==0x300 || msg==0x302 || msg==0x7b;
        }
        protected override void WndProc(ref Message m) {
            if (IsTransfer(m.Msg)) { BlockedTransfers++; m.Result=IntPtr.Zero; return; }
            base.WndProc(ref m);
        }
        protected override bool ProcessCmdKey(ref Message m, Keys keyData) {
            if ((keyData & Keys.Control)==Keys.Control ||
                (keyData & Keys.Shift)==Keys.Shift &&
                    ((keyData & Keys.KeyCode)==Keys.Insert || (keyData & Keys.KeyCode)==Keys.Delete) ||
                (keyData & Keys.KeyCode)==Keys.Apps ||
                keyData==(Keys.Shift|Keys.F10)) return true;
            return base.ProcessCmdKey(ref m,keyData);
        }
        public void ClearCode() { Text=String.Empty; UseSystemPasswordChar=true; }
    }

    // No public payload/token property and no secret-bearing ToString().
    // Raw pipe bytes never cross into a PowerShell result/event object.
    public sealed class SecretResult : IDisposable {
        private char[] token;
        public string Code { get; private set; }
        public long ExpiresMilliseconds { get; private set; }
        internal SecretResult(string code) { Code=code; }
        internal static SecretResult Parse(byte[] bytes) {
            try {
                string text=new UTF8Encoding(false,true).GetString(bytes);
                Match match=Regex.Match(text,@"\A([A-Za-z0-9_-]{43})\n([0-9]{13})\n\z");
                long expiry;
                if (!match.Success || !Int64.TryParse(match.Groups[2].Value,out expiry))
                    return new SecretResult("code_format_rejected");
                long now=DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
                if (expiry<=now || expiry>now+3600000)
                    return new SecretResult("code_unavailable_or_stale");
                return new SecretResult("code_read_private") {
                    token=match.Groups[1].Value.ToCharArray(), ExpiresMilliseconds=expiry
                };
            } catch { return new SecretResult("code_format_rejected"); }
        }
        public void Present(CodeBox box) {
            if (token==null || DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()>=ExpiresMilliseconds)
                throw new InvalidOperationException("code_unavailable_or_stale");
            box.UseSystemPasswordChar=true; box.Text=new String(token);
        }
        public override string ToString() { return Code; }
        public void Dispose() { if(token!=null) Array.Clear(token,0,token.Length); token=null; }
    }

    // Opaque, in-process, operation-scoped handoff. No token in PS output,
    // async state/event arguments or public payload property.
    public sealed class Operation : IDisposable {
        private readonly object gate=new object();
        private readonly int processId,uiThread;
        private readonly string user;
        private readonly Stopwatch clock=Stopwatch.StartNew();
        private readonly int deadline;
        private SecretResult secret;
        private volatile bool cancelled,finished,uncertain;
        private string code="pending",url;
        private int children;
        private Operation(int milliseconds) {
            processId=Process.GetCurrentProcess().Id;uiThread=Thread.CurrentThread.ManagedThreadId;
            user=WindowsIdentity.GetCurrent().User.Value;deadline=milliseconds;
        }
        public static Operation FromUi(int milliseconds) {
            if(milliseconds<1 || milliseconds>60000 || Thread.CurrentThread.GetApartmentState()!=ApartmentState.STA ||
                !Desktop.Available()) throw new InvalidOperationException("interactive_sta_desktop_required");
            return new Operation(milliseconds);
        }
        public void Check() {
            if(Process.GetCurrentProcess().Id!=processId || WindowsIdentity.GetCurrent().User.Value!=user)
                throw new InvalidOperationException("worker_identity_rejected");
            if(Cancelled) throw new InvalidOperationException("operation_cancelled");
        }
        public bool Cancelled { get { return cancelled || clock.ElapsedMilliseconds>=deadline; } }
        public bool Finished { get { return finished; } }
        public int ActiveChildren { get { lock(gate) return children; } }
        public bool HasPrivateResult { get { lock(gate) return secret!=null; } }
        public bool CleanupConfirmed { get { lock(gate) return finished && children==0 && !uncertain; } }
        public string Code { get { lock(gate) return Cancelled ? "operation_cancelled" : code; } }
        public string BrowserUrl { get { lock(gate) return Cancelled ? null : url; } }
        internal void ChildStarted() { lock(gate) { children++; } }
        internal void ChildEnded(bool confirmed) { lock(gate) { children--; if(!confirmed) uncertain=true; } }
        public void Uncertain() { uncertain=true; }
        private static void ValidateUrl(string verifiedUrl) {
            Uri parsed;
            if(!Uri.TryCreate(verifiedUrl,UriKind.Absolute,out parsed) || parsed.Scheme!="http" ||
                parsed.Host!="127.0.0.1" || parsed.UserInfo!="" || parsed.Query!="" || parsed.Fragment!="" ||
                parsed.AbsolutePath!="/") throw new InvalidOperationException("browser_url_rejected");
        }
        public void Complete(SecretResult value,string verifiedUrl) {
            lock(gate) {
                if(Cancelled) { value.Dispose();return; }
                ValidateUrl(verifiedUrl);secret=value;code=value.Code;url=verifiedUrl;
            }
        }
        public void CompleteBrowser(string verifiedUrl) {
            lock(gate) {
                if(Cancelled) return;
                ValidateUrl(verifiedUrl);
                url=verifiedUrl;code="browser_verified";
            }
        }
        public void Fail() { lock(gate) { code="first_access_unavailable"; if(secret!=null)secret.Dispose();secret=null; } }
        public void Finish() { finished=true; }
        public bool Present(CodeBox box) {
            if(Thread.CurrentThread.ManagedThreadId!=uiThread || box.InvokeRequired || box.IsDisposed)
                throw new InvalidOperationException("presentation_thread_rejected");
            lock(gate) {
                if(!finished || Cancelled || uncertain || children!=0 || secret==null) return false;
                try { secret.Present(box);return true; }
                finally { secret.Dispose();secret=null; }
            }
        }
        public void Cancel() {
            cancelled=true;
            lock(gate) { if(secret!=null)secret.Dispose();secret=null;url=null; }
        }
        public void Dispose() { Cancel(); }
        public override string ToString() { return "opaque_first_access_operation"; }
    }

    internal sealed class BoundedBytes {
        internal byte[] Data; internal bool Overflow; internal bool Failed;
    }
    internal sealed class ProcessBytes {
        internal byte[] Out,Error; internal int Exit=-1; internal bool Uncertain=true;
        internal void Clear() {
            if(Out!=null)Array.Clear(Out,0,Out.Length);
            if(Error!=null)Array.Clear(Error,0,Error.Length);
        }
    }
    public sealed class ObservationResult {
        public string stdout,stderr;public int exit_code;public bool timed_out;
    }
    public static class PrivatePipe {
        private static BoundedBytes Read(Stream source,int maximum) {
            byte[] buffer=new byte[128];
            using (MemoryStream destination=new MemoryStream()) {
                try {
                    int n;
                    while ((n=source.Read(buffer,0,Math.Min(buffer.Length,maximum+1-(int)destination.Length)))>0) {
                        destination.Write(buffer,0,n);
                        if(destination.Length>maximum) return new BoundedBytes {Overflow=true};
                    }
                    return new BoundedBytes {Data=destination.ToArray()};
                } catch { return new BoundedBytes {Failed=true}; }
                finally {
                    Array.Clear(buffer,0,buffer.Length);
                    ArraySegment<byte> segment;
                    if(destination.TryGetBuffer(out segment))
                        Array.Clear(segment.Array,segment.Offset,segment.Count);
                }
            }
        }
        private static ProcessBytes Execute(string executable,string arguments,int milliseconds,
            int outputLimit,int errorLimit,Operation operation) {
            ProcessBytes result=new ProcessBytes();
            using(Process p=new Process()) {
                p.StartInfo=new ProcessStartInfo(executable,arguments) {
                    UseShellExecute=false, CreateNoWindow=true,
                    RedirectStandardOutput=true, RedirectStandardError=true
                };
                Task<BoundedBytes> stdout=null,stderr=null;bool started=false,clean=true;
                try {
                    if(operation!=null)operation.Check();
                    if(milliseconds<1 || milliseconds>45000 || !p.Start())
                        return result;
                    started=true;if(operation!=null)operation.ChildStarted();
                    stdout=Task.Run(()=>Read(p.StandardOutput.BaseStream,outputLimit));
                    stderr=Task.Run(()=>Read(p.StandardError.BaseStream,errorLimit));
                    Stopwatch clock=Stopwatch.StartNew();
                    while(!p.WaitForExit(10)) {
                        if(operation!=null && operation.Cancelled || clock.ElapsedMilliseconds>=milliseconds ||
                            stdout.IsCompleted && (stdout.Result.Overflow || stdout.Result.Failed) ||
                            stderr.IsCompleted && (stderr.Result.Overflow || stderr.Result.Failed)) {
                            return result;
                        }
                    }
                    while(!stdout.IsCompleted || !stderr.IsCompleted) {
                        if(operation!=null && operation.Cancelled || clock.ElapsedMilliseconds>=milliseconds) return result;
                        Thread.Sleep(10);
                    }
                    BoundedBytes output=stdout.Result,error=stderr.Result;
                    if(output.Overflow || error.Overflow || output.Failed || error.Failed)
                        return result;
                    if(operation!=null)operation.Check();
                    result.Out=(byte[])output.Data.Clone();result.Error=(byte[])error.Data.Clone();
                    result.Exit=p.ExitCode;result.Uncertain=false;return result;
                } catch { return result; }
                finally {
                    if(started) {
                        try { if(!p.HasExited) { p.Kill();clean=p.WaitForExit(500); } } catch { clean=false; }
                    }
                    try { if(started) { p.StandardOutput.Close(); p.StandardError.Close(); } } catch { clean=false; }
                    if(stdout!=null && stderr!=null) {
                        try { clean=Task.WaitAll(new Task[]{stdout,stderr},500) && clean; } catch { clean=false; }
                        foreach(Task<BoundedBytes> task in new[]{stdout,stderr}) {
                            if(task.Status==TaskStatus.RanToCompletion && task.Result.Data!=null)
                                Array.Clear(task.Result.Data,0,task.Result.Data.Length);
                        }
                    }
                    if(started && operation!=null)operation.ChildEnded(clean);
                    if(!clean) { result.Clear();result.Uncertain=true; }
                }
            }
        }
        public static SecretResult Run(string executable,string arguments,int milliseconds) {
            return Run(executable,arguments,milliseconds,null);
        }
        public static SecretResult Run(string executable,string arguments,int milliseconds,Operation operation) {
            ProcessBytes result=Execute(executable,arguments,milliseconds,256,256,operation);
            try {
                if(result.Uncertain)return new SecretResult("private_reader_uncertain");
                if(result.Exit!=0 || result.Error.Length!=0)return new SecretResult("code_unavailable_or_stale");
                if(operation!=null)operation.Check();
                return SecretResult.Parse(result.Out);
            } catch { return new SecretResult("operation_cancelled"); }
            finally { result.Clear(); }
        }
        // Worker-only observational Docker output. Never used for token exec.
        public static ObservationResult Observe(string executable,string arguments,Operation operation) {
            ProcessBytes result=Execute(executable,arguments,10000,1048576,16384,operation);
            try {
                if(result.Uncertain)return new ObservationResult {stdout="",stderr="",exit_code=-1,timed_out=true};
                return new ObservationResult {stdout=new UTF8Encoding(false,true).GetString(result.Out),
                    stderr=new UTF8Encoding(false,true).GetString(result.Error),exit_code=result.Exit,timed_out=false};
            } catch { return new ObservationResult {stdout="",stderr="",exit_code=-1,timed_out=true}; }
            finally { result.Clear(); }
        }
    }
}
