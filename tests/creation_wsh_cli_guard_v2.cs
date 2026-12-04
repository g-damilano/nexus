// Test-only representation guard. No process, UI or launch operations.
using System;
using System.Runtime.InteropServices;

public static class CreationWshCliGuardV2 {
    // Same native adapter as the private read-only recovery analysis.
    [DllImport("shell32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern IntPtr CommandLineToArgvW(string s,out int n);
    [DllImport("kernel32.dll")] private static extern IntPtr LocalFree(IntPtr p);
    public static string[] Parse(string s){
        if(s==null)throw new ArgumentNullException("s");
        int n;IntPtr p=CommandLineToArgvW(s,out n);
        if(p==IntPtr.Zero)throw new InvalidOperationException("native_argv_unavailable");
        try{
            var a=new string[n];
            for(int i=0;i<n;i++)a[i]=Marshal.PtrToStringUni(Marshal.ReadIntPtr(p,i*IntPtr.Size));
            return a;
        }finally{LocalFree(p);}
    }
    public static bool Matches(string actual,string expected){
        if(actual==null || expected==null || expected.Length<3 || expected[0]!='"')return false;
        int close=expected.IndexOf('"',1);
        if(close<2 || close+1>=expected.Length || expected[close+1]!=' ')return false;
        // Two literal complete bodies only: never trim, collapse or normalize.
        string extraSeparator=expected.Insert(close+1," ");
        if(!String.Equals(actual,expected,StringComparison.Ordinal) &&
            !String.Equals(actual,extraSeparator,StringComparison.Ordinal))return false;
        string[] want=Parse(expected),got=Parse(actual);
        if(want.Length!=9 || got.Length!=9)return false;
        for(int i=0;i<9;i++)
            if(!String.Equals(want[i],got[i],StringComparison.Ordinal))return false;
        return true;
    }
}
