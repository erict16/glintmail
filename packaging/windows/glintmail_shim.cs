using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

// Tiny native Windows launcher for the `glintmail` command.
// Unlike a .cmd batch file (where cmd.exe silently truncates %* at the first newline),
// this forwards the untouched Unicode command line straight to glintmail-cli.exe via CreateProcessW.
class GlintmailShim {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO {
        public int cb; public string r1, r2, r3;
        public int x, y, xs, ys, xcc, ycc, fa, fl;
        public short sw, r4; public IntPtr r5, hIn, hOut, hErr;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public int pid, tid; }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr GetCommandLineW();

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcessW(
        string app, StringBuilder cmd, IntPtr pa, IntPtr ta, bool inh,
        uint fl, IntPtr env, string cwd, ref STARTUPINFO si, out PROCESS_INFORMATION pi);

    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr h, out uint code);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);

    static string ArgsTail(string full) {
        int i = 0, n = full.Length;
        bool inQuotes = false;
        while (i < n && (inQuotes || !char.IsWhiteSpace(full[i]))) {
            if (full[i] == '"') inQuotes = !inQuotes;
            i++;
        }
        return full.Substring(i);
    }

    static int Main() {
        string self = System.Reflection.Assembly.GetExecutingAssembly().Location;
        string targetFile = Path.Combine(Path.GetDirectoryName(self), "glintmail.target");
        string target = "";
        if (File.Exists(targetFile)) {
            foreach (string line in File.ReadAllLines(targetFile, Encoding.UTF8)) {
                string t = line.Trim();
                if (t.Length > 0 && !t.StartsWith("#")) { target = t; break; }
            }
        }
        if (target.Length == 0 || !File.Exists(target)) {
            Console.Error.WriteLine("glintmail: launcher target not found. Reinstall from Glintmail > Settings > Command line.");
            return 1;
        }
        string raw = Marshal.PtrToStringUni(GetCommandLineW());
        var cmd = new StringBuilder("\"" + target + "\"" + ArgsTail(raw));
        var si = new STARTUPINFO { cb = Marshal.SizeOf(typeof(STARTUPINFO)) };
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(target, cmd, IntPtr.Zero, IntPtr.Zero, true, 0, IntPtr.Zero, null, ref si, out pi))
            return Marshal.GetLastWin32Error();
        WaitForSingleObject(pi.hProcess, 0xFFFFFFFF);
        uint code;
        GetExitCodeProcess(pi.hProcess, out code);
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        return (int)code;
    }
}
