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
        "faceforge/update_ui.py", "faceforge/ui_style.py"
    };

    [STAThread]
    private static void Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using (var window = new Form())
        using (var layout = new TableLayoutPanel())
        using (var installation = new TextBox())
        using (var archive = new TextBox())
        using (var next = new Button())
        {
            window.Text = "FaceForge Update Starter";
            window.StartPosition = FormStartPosition.CenterScreen;
            window.FormBorderStyle = FormBorderStyle.FixedDialog;
            window.MaximizeBox = false;
            window.ClientSize = new System.Drawing.Size(660, 128);
            layout.Dock = DockStyle.Fill;
            layout.Padding = new Padding(12);
            layout.ColumnCount = 3;
            layout.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            layout.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            layout.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            AddPathRow(layout, 0, "FaceForge.pyw", installation, "FaceForge (FaceForge.pyw)|FaceForge.pyw");
            AddPathRow(layout, 1, "Update-ZIP", archive, "ZIP (*.zip)|*.zip");
            next.Text = "Prüfen / Review";
            next.AutoSize = true;
            next.Click += (sender, args) => SelectInstallation(window, installation.Text, archive.Text);
            layout.Controls.Add(next, 1, 2);
            window.Controls.Add(layout);
            window.AcceptButton = next;
            Application.Run(window);
        }
    }

    private static void AddPathRow(TableLayoutPanel layout, int row, string label, TextBox field, string filter)
    {
        layout.Controls.Add(new Label { Text = label, AutoSize = true, Anchor = AnchorStyles.Left }, 0, row);
        field.Dock = DockStyle.Fill;
        field.AccessibleName = label;
        layout.Controls.Add(field, 1, row);
        var browse = new Button { Text = "…", AccessibleName = label + " / Browse", AutoSize = true };
        browse.Click += (sender, args) =>
        {
            using (var picker = new OpenFileDialog { Title = label, Filter = filter, CheckFileExists = true })
            {
                if (picker.ShowDialog(layout.FindForm()) == DialogResult.OK)
                    field.Text = picker.FileName;
            }
        };
        layout.Controls.Add(browse, 2, row);
    }

    private static void SelectInstallation(Form window, string installation, string archive)
    {
        string temporary = null;
        try
        {
            string script = Path.GetFullPath(installation.Trim());
            if (!String.Equals(Path.GetFileName(script), "FaceForge.pyw", StringComparison.OrdinalIgnoreCase)
                || !File.Exists(script))
                throw new InvalidOperationException("Select an existing FaceForge.pyw / Vorhandene FaceForge.pyw auswählen.");
            string root = Path.GetDirectoryName(script);
            archive = Path.GetFullPath(archive.Trim());
            if (!String.Equals(Path.GetExtension(archive), ".zip", StringComparison.OrdinalIgnoreCase)
                || !File.Exists(archive))
                throw new InvalidOperationException("Select an existing update ZIP / Vorhandenes Update-ZIP auswählen.");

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
            arguments.Append(" ");
            arguments.Append(Quote(archive));
            Process.Start(new ProcessStartInfo(python, arguments.ToString())
            {
                WorkingDirectory = root,
                UseShellExecute = false,
                CreateNoWindow = true,
                WindowStyle = ProcessWindowStyle.Hidden
            });
            temporary = null;
            window.Close();
        }
        catch (Exception error)
        {
            MessageBox.Show(window, error.Message, "FaceForge Update", MessageBoxButtons.OK, MessageBoxIcon.Error);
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
