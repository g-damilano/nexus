// External, PID-bound Win32 inspection only. Never injected into the app.
using System;
using System.Runtime.InteropServices;
using System.Text;

public sealed class CreationInitialView {
    internal IntPtr Handle;
    public int MatchingWindows,Edits,EmptyEdits,InitialLabelEdits;
    public bool Visible,WindowEnabled,InitialStatus,CheckEnabled,CreateDisabled;
    public bool HandoffDisabled,CloseEnabled,ConsentDisabledUnchecked,ReadFailed;
    public bool SafeEdit {
        get{return MatchingWindows==1 && Visible && WindowEnabled && InitialStatus &&
            CheckEnabled && CreateDisabled && HandoffDisabled && CloseEnabled &&
            ConsentDisabledUnchecked && Edits==3 && EmptyEdits==2 && InitialLabelEdits==1 && !ReadFailed;}
    }
}
public static class CreationOwnedWindow {
    private delegate bool Visit(IntPtr h,IntPtr p);
    [DllImport("user32.dll")] private static extern bool EnumWindows(Visit v,IntPtr p);
    [DllImport("user32.dll")] private static extern bool EnumChildWindows(IntPtr h,Visit v,IntPtr p);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] private static extern int GetWindowText(IntPtr h,StringBuilder b,int n);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] private static extern int GetClassName(IntPtr h,StringBuilder b,int n);
    [DllImport("user32.dll")] private static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] private static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32.dll",EntryPoint="GetWindowLongW")] private static extern int GetWindowLong(IntPtr h,int n);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,EntryPoint="SendMessageTimeoutW")]
    private static extern IntPtr TextMessage(IntPtr h,uint m,UIntPtr w,StringBuilder l,uint f,uint t,out UIntPtr r);
    [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW")]
    private static extern IntPtr NumberMessage(IntPtr h,uint m,UIntPtr w,IntPtr l,uint f,uint t,out UIntPtr r);
    [DllImport("user32.dll")] private static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);
    private static string Caption(IntPtr h){var b=new StringBuilder(512);GetWindowText(h,b,b.Capacity);return b.ToString();}
    private static string Class(IntPtr h){var b=new StringBuilder(256);GetClassName(h,b,b.Capacity);return b.ToString();}
    private static string Text(IntPtr h,CreationInitialView s){
        var b=new StringBuilder(4096);UIntPtr result;
        if(TextMessage(h,0x000D,(UIntPtr)b.Capacity,b,2,250,out result)==IntPtr.Zero)s.ReadFailed=true;
        return b.ToString();
    }
    public static CreationInitialView Inspect(uint pid){
        var s=new CreationInitialView();
        EnumWindows((h,p)=>{
            uint owner;GetWindowThreadProcessId(h,out owner);
            if(owner!=pid)return true; // No text/class/control read of other processes.
            if(Caption(h)!="Nexus - create local candidate" || !Class(h).StartsWith("WindowsForms10.Window"))return true;
            s.MatchingWindows++;s.Handle=h;s.Visible=IsWindowVisible(h);s.WindowEnabled=IsWindowEnabled(h);
            EnumChildWindows(h,(c,x)=>{
                uint childOwner;GetWindowThreadProcessId(c,out childOwner);if(childOwner!=pid)return true;
                string kind=Class(c);
                if(!kind.StartsWith("WindowsForms10.EDIT") && !kind.StartsWith("WindowsForms10.BUTTON") &&
                    !kind.StartsWith("WindowsForms10.STATIC"))return true;
                string text=Text(c,s);bool enabled=IsWindowEnabled(c);
                if(kind.StartsWith("WindowsForms10.EDIT")){
                    s.Edits++;
                    if(!enabled || (GetWindowLong(c,-16)&0x0800)!=0)s.ReadFailed=true;
                    if(text=="")s.EmptyEdits++;
                    if(text=="My Nexus")s.InitialLabelEdits++;
                }
                if(text=="No creation requested.")s.InitialStatus=true;
                if(text=="Check prerequisites (no creation)")s.CheckEnabled=enabled;
                if(text=="Create this new instance")s.CreateDisabled=!enabled;
                if(text=="Open protected first access (no automatic Read)")s.HandoffDisabled=!enabled;
                if(text=="Cancel / close")s.CloseEnabled=enabled;
                if(text.StartsWith("I approve these new resources.")){
                    UIntPtr check;
                    bool read=NumberMessage(c,0x00F0,UIntPtr.Zero,IntPtr.Zero,2,250,out check)!=IntPtr.Zero;
                    s.ConsentDisabledUnchecked=read && !enabled && check==UIntPtr.Zero;
                    if(!read)s.ReadFailed=true;
                }
                return true;
            },IntPtr.Zero);
            return true;
        },IntPtr.Zero);
        return s;
    }
    public static bool NormalCloseIfStillInitial(uint pid,CreationInitialView first){
        if(first==null || !first.SafeEdit)return false;
        CreationInitialView second=Inspect(pid);
        if(!second.SafeEdit || second.Handle!=first.Handle)return false;
        uint owner;GetWindowThreadProcessId(second.Handle,out owner);
        return owner==pid && PostMessage(second.Handle,0x0010,IntPtr.Zero,IntPtr.Zero);
    }
}
