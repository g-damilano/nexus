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

    internal sealed class BoundedBytes {
        internal byte[] Data; internal bool Overflow; internal bool Failed;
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
        public static SecretResult Run(string executable,string arguments,int milliseconds) {
            // Production caller supplies a fixed executable and constant exec
            // program; arbitrary process use exists only as isolated fixture seam.
            using(Process p=new Process()) {
                p.StartInfo=new ProcessStartInfo(executable,arguments) {
                    UseShellExecute=false, CreateNoWindow=true,
                    RedirectStandardOutput=true, RedirectStandardError=true
                };
                Task<BoundedBytes> stdout=null,stderr=null;
                try {
                    if(milliseconds<1 || milliseconds>45000 || !p.Start())
                        return new SecretResult("private_reader_failed");
                    stdout=Task.Run(()=>Read(p.StandardOutput.BaseStream,256));
                    stderr=Task.Run(()=>Read(p.StandardError.BaseStream,256));
                    Stopwatch clock=Stopwatch.StartNew();
                    while(!p.WaitForExit(10)) {
                        if(clock.ElapsedMilliseconds>=milliseconds ||
                            stdout.IsCompleted && (stdout.Result.Overflow || stdout.Result.Failed) ||
                            stderr.IsCompleted && (stderr.Result.Overflow || stderr.Result.Failed)) {
                            p.Kill(); p.WaitForExit(5000);
                            return new SecretResult("private_reader_uncertain");
                        }
                    }
                    int remaining=Math.Max(1,milliseconds-(int)clock.ElapsedMilliseconds);
                    if(!Task.WaitAll(new Task[]{stdout,stderr},remaining))
                        return new SecretResult("private_reader_uncertain");
                    BoundedBytes output=stdout.Result,error=stderr.Result;
                    if(output.Overflow || error.Overflow || output.Failed || error.Failed)
                        return new SecretResult("private_reader_uncertain");
                    if(p.ExitCode!=0 || error.Data.Length!=0)
                        return new SecretResult("code_unavailable_or_stale");
                    return SecretResult.Parse(output.Data);
                } catch { return new SecretResult("private_reader_failed"); }
                finally {
                    try { if(!p.HasExited) { p.Kill(); p.WaitForExit(5000); } } catch {}
                    // Closing redirected streams also breaks inherited-pipe waits.
                    try { p.StandardOutput.Close(); p.StandardError.Close(); } catch {}
                    if(stdout!=null && stderr!=null) {
                        try { Task.WaitAll(new Task[]{stdout,stderr},5000); } catch {}
                        foreach(Task<BoundedBytes> task in new[]{stdout,stderr}) {
                            if(task.Status==TaskStatus.RanToCompletion && task.Result.Data!=null)
                                Array.Clear(task.Result.Data,0,task.Result.Data.Length);
                        }
                    }
                }
            }
        }
    }
}
