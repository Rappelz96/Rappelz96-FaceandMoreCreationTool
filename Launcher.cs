using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    private static void Main()
    {
        string folder = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(folder, "runtime", "pythonw.exe");
        if (!File.Exists(python))
            python = Path.Combine(folder, ".venv", "Scripts", "pythonw.exe");

        string script = Path.Combine(folder, "FaceForge.pyw");
        if (!File.Exists(python) || !File.Exists(script))
        {
            MessageBox.Show(
                "FaceForge could not find its runtime or FaceForge.pyw. Extract the complete release folder, then start the EXE again.",
                "Rappelz96 FaceandMoreCreationTool",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
            return;
        }

        try
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = python,
                Arguments = "-I \"" + script + "\"",
                WorkingDirectory = folder,
                UseShellExecute = false,
                CreateNoWindow = true,
                WindowStyle = ProcessWindowStyle.Hidden
            });
        }
        catch (Exception ex)
        {
            MessageBox.Show(
                ex.Message,
                "Could not start FaceForge",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
        }
    }
}
