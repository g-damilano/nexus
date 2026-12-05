// Local creation candidate: observe ONLY fixed owned PowerShell children.
// Never Kill/Stop/cancel a mutating creator or dispose a running child.
using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Collections.Generic;

namespace NexusCreationV1 {
    internal sealed class Capture {
        internal byte[] Bytes; internal bool Eof,Overflow,Failed;
    }
    public sealed class Child {
        private Process process;
        private Task<Capture> output,error;
        private bool startAttempted,noChild,uncertain,disposed;
        private readonly Stopwatch clock=Stopwatch.StartNew();
        private readonly string stage,root,name;
        private readonly int port;
        // Registry owns custody even if the caller throws before assignment.
        private static readonly List<Child> custody=new List<Child>();
        public static int CustodyCount {get{lock(custody)return custody.Count;}}
        public static Child[] Snapshot(){lock(custody)return custody.ToArray();}
        public string Outcome {get;private set;}
        public bool Verified {get;private set;}
        public bool StartupUncertain {get{return uncertain;}}
        public double Seconds {get{return clock.Elapsed.TotalSeconds;}}
        public bool Truncated {get{return output!=null && output.IsCompleted && output.Result.Overflow ||
            error!=null && error.IsCompleted && error.Result.Overflow;}}
        private Child(string kind,string instanceRoot,string instance,int instancePort) {
            stage=kind;root=instanceRoot;name=instance;port=instancePort;Outcome="PENDING";
        }
        private static string Quote(string s) {
            StringBuilder b=new StringBuilder("\"");int slash=0;
            foreach(char c in s){
                if(c=='\\'){slash++;continue;}
                b.Append('\\',c=='"'?slash*2+1:slash);b.Append(c);slash=0;
            }
            b.Append('\\',slash*2);b.Append('"');return b.ToString();
        }
        private static Capture Drain(Stream stream) {
            byte[] buffer=new byte[1024];
            using(MemoryStream memory=new MemoryStream()){
                bool overflow=false;
                try {
                    int n;
                    while((n=stream.Read(buffer,0,buffer.Length))>0){
                        int keep=Math.Min(n,65536-(int)memory.Length);
                        if(keep>0)memory.Write(buffer,0,keep);
                        if(keep<n)overflow=true; // Continue draining; NEVER kill creator.
                    }
                    return new Capture{Bytes=memory.ToArray(),Eof=true,Overflow=overflow};
                }catch{return new Capture{Failed=true};}
                finally {
                    Array.Clear(buffer,0,buffer.Length);
                    ArraySegment<byte> segment;
                    if(memory.TryGetBuffer(out segment))Array.Clear(segment.Array,segment.Offset,segment.Count);
                }
            }
        }
        private static Child Start(string stage,string source,string root,string name,int port) {
            return Start(stage,source,root,name,port,
                "sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f","");
        }
        private static Child Start(string stage,string source,string root,string name,int port,string image,string subnet) {
            Child owned=new Child(stage,root,name,port);
            lock(custody)custody.Add(owned);
            try {
                // All Process/property/start/stream allocations under custody.
                owned.process=new Process();
                string script=stage=="CREATE"?"New-FirstAccessCandidate.ps1":
                    stage=="PREFLIGHT"?"CreationChecks.ps1":"CreationChecks.ps1";
                List<string> args=new List<string>{"-NoProfile","-NonInteractive","-STA","-ExecutionPolicy","Bypass",
                    "-File",Path.Combine(source,script)};
                if(stage=="CREATE") {
                    args.AddRange(new[]{"-BundleDirectory",Path.Combine(root,"bundle"),
                        "-EvidenceDirectory",Path.Combine(root,"evidence"),"-InstanceName",name,
                        "-StateVolume",name+"-state","-Port",port.ToString(),"-ApproveCreation"});
                }else{
                    args.AddRange(new[]{"-Stage",stage,"-InstanceRoot",root,"-InstanceName",name,"-Port",port.ToString()});
                }
                args.AddRange(new[]{"-ImageId",image});
                if(!String.IsNullOrEmpty(subnet))args.AddRange(new[]{"-NetworkSubnet",subnet});
                StringBuilder command=new StringBuilder();
                foreach(string arg in args){if(command.Length>0)command.Append(' ');command.Append(Quote(arg));}
                owned.process.StartInfo=new ProcessStartInfo(
                    @"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",command.ToString()){
                        UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true};
                owned.startAttempted=true;
                if(!owned.process.Start()){owned.uncertain=true;owned.Outcome="UNKNOWN";return owned;}
                owned.output=Task.Run(()=>Drain(owned.process.StandardOutput.BaseStream));
                owned.error=Task.Run(()=>Drain(owned.process.StandardError.BaseStream));
                return owned;
            }catch{
                // Start can throw after association. Never infer absence from
                // a thrown Start or silently dispose an associated child.
                owned.noChild=!owned.startAttempted;
                owned.uncertain=!owned.noChild;owned.Outcome="UNKNOWN";
                return owned;
            }
        }
        public static Child Preflight(string source,string root,string name,int port){return Start("PREFLIGHT",source,root,name,port);}
        public static Child Create(string source,string root,string name,int port){return Start("CREATE",source,root,name,port);}
        public static Child Handoff(string source,string root,string name,int port){return Start("HANDOFF",source,root,name,port);}
        public static Child Verify(string source,string root,string name,int port){return Start("VERIFY",source,root,name,port);}
        public static Child Preflight(string source,string root,string name,int port,string image,string subnet){return Start("PREFLIGHT",source,root,name,port,image,subnet);}
        public static Child Create(string source,string root,string name,int port,string image,string subnet){return Start("CREATE",source,root,name,port,image,subnet);}
        public static Child Handoff(string source,string root,string name,int port,string image,string subnet){return Start("HANDOFF",source,root,name,port,image,subnet);}
        public static Child Verify(string source,string root,string name,int port,string image,string subnet){return Start("VERIFY",source,root,name,port,image,subnet);}
        public bool Terminal {
            get{
                if(noChild)return true;
                try{
                    return !uncertain && process!=null && process.HasExited && output!=null && error!=null &&
                        output.IsCompleted && error.IsCompleted && output.Result.Eof && error.Result.Eof;
                }catch{uncertain=true;return false;}
            }
        }
        public void Evaluate() {
            if(!Terminal)return;
            Outcome="UNKNOWN";Verified=false;
            try{
                if(noChild || uncertain || process.ExitCode!=0 || Truncated ||
                    output.Result.Failed || error.Result.Failed || error.Result.Bytes.Length!=0)return;
                string text=new UTF8Encoding(false,true).GetString(output.Result.Bytes);
                var d=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(text);
                if(stage=="PREFLIGHT" && (string)d["outcome"]=="PREFLIGHT_READY"){
                    Outcome="PREFLIGHT_READY";Verified=true;
                }else if(stage=="VERIFY" && (string)d["outcome"]=="FRESH_VERIFIED" &&
                    (string)d["url"]=="http://127.0.0.1:"+port){
                    Outcome="FRESH_VERIFIED";Verified=true;
                }else if(stage=="HANDOFF" && (string)d["outcome"]=="HANDOFF_CLOSED" &&
                    (string)d["url"]=="http://127.0.0.1:"+port){
                    Outcome="HANDOFF_CLOSED";Verified=true;
                }else if(stage=="CREATE" && (string)d["outcome"]=="MANAGEMENT_HEALTH_VERIFIED" &&
                    (string)d["url"]=="http://127.0.0.1:"+port &&
                    String.Equals(Path.GetFullPath((string)d["ownership_manifest"]),
                        Path.Combine(root,"evidence","ownership.json"),StringComparison.OrdinalIgnoreCase) &&
                    System.Text.RegularExpressions.Regex.IsMatch((string)d["container_id"],@"\A[0-9a-f]{64}\z") &&
                    (string)d["container"]==name+"-management" && (string)d["volume"]==name+"-state"){
                    Outcome="CREATOR_REPORTED_HEALTHY";Verified=true;
                }
            }catch{Outcome="UNKNOWN";Verified=false;}
        }
        public bool Release() {
            if(disposed)return true;
            if(!Terminal)return false;
            try{
                if(output!=null && output.IsCompleted && output.Result.Bytes!=null)
                    Array.Clear(output.Result.Bytes,0,output.Result.Bytes.Length);
                if(error!=null && error.IsCompleted && error.Result.Bytes!=null)
                    Array.Clear(error.Result.Bytes,0,error.Result.Bytes.Length);
                if(process!=null)process.Dispose();
                disposed=true;lock(custody)custody.Remove(this);return true;
            }catch{uncertain=true;return false;}
        }
        public override string ToString(){return "owned_creation_child";}
    }
}
