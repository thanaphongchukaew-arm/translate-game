// GameTranslator.exe at the project root: starts the real app in dist\GameTranslator.
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

static class Launcher
{
    [STAThread]
    static int Main(string[] args)
    {
        string dir = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "dist", "GameTranslator");
        string exe = Path.Combine(dir, "GameTranslator.exe");
        if (!File.Exists(exe))
        {
            MessageBox.Show("Not found: " + exe + "\nRun scripts\\build_exe.ps1 first.", "GameTranslator");
            return 1;
        }
        var info = new ProcessStartInfo(exe, string.Join(" ", args));
        info.WorkingDirectory = dir;
        info.UseShellExecute = false;
        using (var p = Process.Start(info))
        {
            if (args.Length == 0) return 0;
            p.WaitForExit();
            return p.ExitCode;
        }
    }
}
