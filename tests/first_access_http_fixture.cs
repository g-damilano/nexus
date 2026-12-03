// Test-only numeric-loopback HTTP fixture, in the qualifier process.
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

public sealed class NexusHealthFixture : IDisposable {
    private readonly TcpListener listener;
    private readonly List<TcpClient> clients=new List<TcpClient>();
    private readonly Task accept;
    private volatile bool stopped;
    public static NexusHealthFixture Current;
    public readonly string Url;
    public volatile string Mode,Phase;
    public int Requests,ProxyRequests,RedirectTargets,PeerClosed,Active,AbortCalls,DisposeCalls,ReadCalls,PrivateReads;
    public int RequestCalls,ProxySeeded,ProxyNullAtSend,ReadWaiting;
    public const string Canary="NEXUS_HTTP_FIXTURE_BODY_CANARY";
    public NexusHealthFixture() {
        listener=new TcpListener(IPAddress.Loopback,0);
        listener.Server.ExclusiveAddressUse=true;listener.Start();
        int port=((IPEndPoint)listener.LocalEndpoint).Port;
        if(port>=18765 && port<=18773 || port==18780 || port==18790 || port==18791 || port==18792) {
            listener.Stop();throw new InvalidOperationException("fixture_port_excluded");
        }
        Url="http://127.0.0.1:"+port;Current=this;
        accept=Task.Run((Action)Accept);
    }
    public void Reset(string mode) {
        if(Active!=0)throw new InvalidOperationException("fixture_client_not_drained");
        Mode=mode;Phase="idle";Requests=ProxyRequests=RedirectTargets=PeerClosed=0;
        AbortCalls=DisposeCalls=ReadCalls=PrivateReads=RequestCalls=ProxySeeded=ProxyNullAtSend=ReadWaiting=0;
    }
    public static HttpWebRequest Create(string url) {
        NexusHealthFixture f=Current;
        if(url!=f.Url+"/health")throw new InvalidOperationException("fixture_url_rejected");
        HttpWebRequest r=(HttpWebRequest)WebRequest.Create(url);
        if(f.Mode=="proxy_refusal") {r.Proxy=new WebProxy(f.Url,false);Interlocked.Increment(ref f.ProxySeeded);}
        return r;
    }
    public static WebResponse Response(HttpWebRequest request) {
        NexusHealthFixture f=Current;
        if(request.RequestUri.AbsoluteUri!=f.Url+"/health")throw new InvalidOperationException("fixture_url_rejected");
        Interlocked.Increment(ref f.RequestCalls);
        if(request.Proxy==null)Interlocked.Increment(ref f.ProxyNullAtSend);
        return request.GetResponse();
    }
    public static int Read(Stream stream,byte[] bytes,int offset,int length) {
        NexusHealthFixture f=Current;
        int call=Interlocked.Increment(ref f.ReadCalls);
        if(call>=2)Interlocked.Exchange(ref f.ReadWaiting,1);
        try{return stream.Read(bytes,offset,length);}
        finally{Interlocked.Exchange(ref f.ReadWaiting,0);}
    }
    public static void Abort(HttpWebRequest request) {
        request.Abort();Interlocked.Increment(ref Current.AbortCalls);
    }
    public static void CloseResponse(WebResponse response) {
        response.Dispose();Interlocked.Increment(ref Current.DisposeCalls);
    }
    private void Accept() {
        while(!stopped) {
            try {
                if(!listener.Pending()){Thread.Sleep(5);continue;}
                TcpClient client=listener.AcceptTcpClient();
                lock(clients)clients.Add(client);
                Interlocked.Increment(ref Active);
                Task.Run(()=>Serve(client));
            }catch{if(!stopped)Thread.Sleep(5);}
        }
    }
    private static void Write(NetworkStream stream,string value) {
        byte[] bytes=Encoding.ASCII.GetBytes(value);
        try{stream.Write(bytes,0,bytes.Length);stream.Flush();}
        finally{Array.Clear(bytes,0,bytes.Length);}
    }
    private bool Closed(TcpClient client) {
        try{return client.Client.Poll(0,SelectMode.SelectRead) && client.Client.Available==0;}
        catch(SocketException){return true;}
        catch(ObjectDisposedException){return true;}
    }
    private bool WaitClosed(TcpClient client,int milliseconds) {
        var watch=System.Diagnostics.Stopwatch.StartNew();
        while(watch.ElapsedMilliseconds<milliseconds && !stopped) {
            if(Closed(client))return true;
            Thread.Sleep(5);
        }
        return false;
    }
    private void Serve(TcpClient client) {
        bool peer=false;
        try {
            NetworkStream stream=client.GetStream();stream.ReadTimeout=1000;stream.WriteTimeout=1000;
            StringBuilder header=new StringBuilder();
            while(header.Length<4096) {
                int b=stream.ReadByte();if(b<0)throw new IOException();
                header.Append((char)b);
                if(header.ToString().EndsWith("\r\n\r\n",StringComparison.Ordinal))break;
            }
            if(header.Length>=4096)throw new IOException();
            string first=header.ToString().Split('\r')[0];
            Interlocked.Increment(ref Requests);
            if(first.StartsWith("GET http://",StringComparison.Ordinal))Interlocked.Increment(ref ProxyRequests);
            if(first.Contains("/redirect-target"))Interlocked.Increment(ref RedirectTargets);
            string mode=Mode;
            if(mode=="header_stall" || mode=="header_cancel" || mode=="header_deadline") {
                Phase="header_wait";
                peer=WaitClosed(client,6000);return;
            }
            if(mode=="body_stall" || mode=="body_cancel" || mode=="body_deadline") {
                Write(stream,"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 4096\r\nConnection: close\r\n\r\n{");
                Phase="body_wait";
                if(mode=="body_deadline") {
                    var watch=System.Diagnostics.Stopwatch.StartNew();
                    while(watch.ElapsedMilliseconds<5000 && !stopped) {
                        if(Closed(client)){peer=true;return;}
                        Thread.Sleep(40);
                        try{Write(stream," ");}catch(IOException){peer=true;return;}
                    }
                } else peer=WaitClosed(client,6000);
                return;
            }
            string body="{\"management\":\"available\"}";
            string status="200 OK",extra="";
            if(mode=="http_503"){status="503 Unavailable";body=Canary;}
            if(mode=="redirect" && !first.Contains("/redirect-target")) {
                status="302 Found";extra="Location: "+Url+"/redirect-target\r\n";body=Canary;
            }
            if(mode=="oversize")body=Canary+new String('x',3000);
            if(mode=="malformed_body")body=Canary;
            Write(stream,"HTTP/1.1 "+status+"\r\nContent-Type: application/json\r\n"+extra+
                "Content-Length: "+Encoding.ASCII.GetByteCount(body)+"\r\nConnection: close\r\n\r\n"+body);
            Phase="response_sent";
            peer=WaitClosed(client,5000);
        }catch(IOException){peer=Closed(client);}
        catch(SocketException){peer=Closed(client);}
        finally {
            if(peer)Interlocked.Increment(ref PeerClosed);
            client.Close();lock(clients)clients.Remove(client);
            Interlocked.Decrement(ref Active);
        }
    }
    public bool Drain(int milliseconds) {
        var watch=System.Diagnostics.Stopwatch.StartNew();
        while(Active!=0 && watch.ElapsedMilliseconds<milliseconds)Thread.Sleep(5);
        return Active==0;
    }
    public void Dispose() {
        stopped=true;listener.Stop();
        lock(clients)foreach(TcpClient c in clients)c.Close();
        try{accept.Wait(1000);}catch{}
        Drain(1000);Current=null;
    }
}
