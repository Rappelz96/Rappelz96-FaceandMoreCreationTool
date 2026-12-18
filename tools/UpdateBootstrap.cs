using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
using System.Windows.Forms;

internal static class UpdateBootstrap
{
    private static readonly string[] Files = {
        "tools/install_update.py", "faceforge/__init__.py", "faceforge/editor.py",
        "faceforge/update_installer.py", "faceforge/updates.py", "faceforge/update_messages.json",
        "faceforge/update_ui.py"
    };

    [STAThread]
    private static void Main()
    {
        string temporary = null;
        try
        {
            string root;
            using (var picker = new OpenFileDialog())
            {
                picker.Title = "FaceForge-Installation / FaceForge installation";
                picker.Filter = "FaceForge (FaceForge.pyw)|FaceForge.pyw";
                picker.FileName = "FaceForge.pyw";
                if (picker.ShowDialog() != DialogResult.OK)
                    return;
                root = Path.GetDirectoryName(Path.GetFullPath(picker.FileName));
            }

            string python = Path.Combine(root, "runtime", "pythonw.exe");
            if (!File.Exists(python))
                python = Path.Combine(root, ".venv", "Scripts", "pythonw.exe");
            if (!File.Exists(python))
                throw new InvalidOperationException("FaceForge Python runtime missing / FaceForge-Python-Runtime fehlt.");

            if (IsRuntimeRunning(Path.GetDirectoryName(python)))
                throw new InvalidOperationException("Close FaceForge before updating / FaceForge vor dem Update schließen.");

            temporary = Path.Combine(Path.GetTempPath(), "FaceForge-Update-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(temporary);
            foreach (string name in Files)
            {
                string target = Path.Combine(temporary, name.Replace('/', Path.DirectorySeparatorChar));
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                using (Stream source = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
                using (Stream destination = File.Create(target))
                    source.CopyTo(destination);
            }
            var arguments = new StringBuilder("-I -X utf8 ");
            arguments.Append(Quote(Path.Combine(temporary, "tools", "install_update.py")));
            arguments.Append(" --bootstrap --restart --root ");
            arguments.Append(Quote(root));
            Process.Start(new ProcessStartInfo(python, arguments.ToString())
            {
                WorkingDirectory = root,
                UseShellExecute = false,
                CreateNoWindow = true,
                WindowStyle = ProcessWindowStyle.Hidden
            });
            temporary = null;
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "FaceForge Update", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
        finally
        {
            if (temporary != null && Directory.Exists(temporary))
            {
                try { Directory.Delete(temporary, true); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }

    private static bool IsRuntimeRunning(string runtime)
    {
        foreach (string name in new[] { "python", "pythonw" })
        {
            foreach (Process process in Process.GetProcessesByName(name))
            {
                using (process)
                {
                    try
                    {
                        if (String.Equals(Path.GetDirectoryName(process.MainModule.FileName), runtime,
                                          StringComparison.OrdinalIgnoreCase))
                            return true;
                    }
                    catch (System.ComponentModel.Win32Exception) { }
                    catch (InvalidOperationException) { }
                }
            }
        }
        return false;
    }

    private static string Quote(string value)
    {
        int slashCount = value.Length - value.TrimEnd('\\').Length;
        return "\"" + value + new string('\\', slashCount) + "\"";
    }
}
