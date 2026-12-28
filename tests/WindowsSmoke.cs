using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;

static class Smoke {
    [STAThread]
    static int Main(string[] args) {
        Application.EnableVisualStyles();
        string root = Path.Combine(args[0],"Test user");
        if (Glimmer.Card("NVIDIA GeForce RTX 5070 Ti") != 0 ||
            Glimmer.Card("NVIDIA GeForce RTX 5070 Ti Laptop GPU") != 2 ||
            Glimmer.Card("NVIDIA GeForce RTX 5070") != 2 ||
            Glimmer.Card("NVIDIA GeForce RTX 4070 Ti") != 1) return 2;
        using(var window = new Glimmer(root)) {
            window.ShowInTaskbar = false;
            window.StartPosition = FormStartPosition.Manual;
            window.Location = new Point(-8000,-8000);
            window.Show();
            Application.DoEvents();
            if (!window.vision.Checked || !window.vision.Visible || !window.vision.Text.Contains("1.93 GB")) return 9;
            if (TextRenderer.MeasureText(window.vision.Text, window.vision.Font).Width + 20 > window.vision.Width) return 10;
            using(var shot = new Bitmap(window.Width,window.Height)) {
                window.DrawToBitmap(shot,new Rectangle(0,0,window.Width,window.Height));
                shot.Save(args[1],System.Drawing.Imaging.ImageFormat.Png);
            }
            window.Close();
        }
        Directory.CreateDirectory(root);
        bool rejected = false;
        try { Glimmer.Extract(root); }
        catch(InvalidOperationException) { rejected = true; }
        if (!rejected || Directory.GetFileSystemEntries(root).Length != 0) return 3;
        string test = Path.Combine(root, "Glimmer Workshop");
        Glimmer.Extract(test);
        // Keep the dependency install pristine while exercising a separate edited installation.
        string retry = Path.Combine(root,"Saved settings");
        Glimmer.Extract(retry);
        string preference = Path.Combine(retry,@"outputs\Glimmer-Studio\Research settings.json");
        if (!File.ReadAllText(preference).Contains("\"safe_search\": \"off\"")) return 6;
        File.WriteAllText(preference, "{\"safe_search\":\"on\"}");
        Glimmer.Extract(retry);
        File.WriteAllText(Path.Combine(test,"preserve.txt"),"fixture");
        Glimmer.Extract(test);
        if (File.ReadAllText(Path.Combine(test,"preserve.txt"))!="fixture") return 4;
        if (File.ReadAllText(preference)!="{\"safe_search\":\"on\"}") return 7;
        string visionConfig = Path.Combine(retry,@"outputs\Glimmer-Studio\Vision settings.json");
        File.WriteAllText(visionConfig,"{\"enabled\":\"off\"}");
        Directory.CreateDirectory(Path.Combine(retry,@"work\studio-install"));
        File.WriteAllText(Path.Combine(retry,@"work\studio-install\character.json"),"{}");
        using (var installed = new Glimmer(retry)) {
            if (installed.vision.Checked || installed.SetupVision().Result != "") return 11;
            installed.vision.Checked = true;
            var task = installed.SetupVision();
            var timer = Stopwatch.StartNew();
            while (!task.IsCompleted && timer.Elapsed.TotalSeconds < 30) {
                Application.DoEvents();
                System.Threading.Thread.Sleep(20);
            }
            if (!task.IsCompleted || !task.Result.Contains("disabled") ||
                Directory.Exists(Path.Combine(retry,"Models")) ||
                File.ReadAllText(visionConfig)!="{\"enabled\":\"off\"}") return 12;
        }
        Console.WriteLine("PASS Qwen checkbox, normal start, explicit retry and disabled settings");
        // The download is a separate copy. Only this build's backup enables rollback.
        File.WriteAllText(Path.Combine(retry,"Backup-1.6.3.zip"),"older backup");
        using (var noBackup = new Glimmer(retry)) {
            noBackup.ShowInTaskbar = false;
            noBackup.StartPosition = FormStartPosition.Manual;
            noBackup.Location = new Point(-8000,-8000);
            noBackup.Show();
            if (noBackup.restore.Visible) return 13;
            noBackup.Close();
        }
        File.WriteAllText(Path.Combine(retry,Glimmer.Backup),"new backup");
        using (var undo = new Glimmer(retry)) {
            undo.ShowInTaskbar = false;
            undo.StartPosition = FormStartPosition.Manual;
            undo.Location = new Point(-8000,-8000);
            undo.Show();
            if (!undo.restore.Visible || undo.restore.Text!="Restore previous") return 14;
            undo.Close();
        }
        File.WriteAllText(Path.Combine(retry,"Glimmer.exe"),"different registered installation");
        using (var recovered = new Glimmer(retry)) {
            if (recovered.restore.Text!="Refresh tools" || recovered.vision.Checked) return 15;
        }
        Console.WriteLine("PASS version-specific backup, restore, refresh and previous Qwen opt-out");
        Console.WriteLine("PASS fresh Workshop SafeSearch off and saved override on retry");
        Console.WriteLine("PASS form, card selection, conflict, extraction and retry");
        using(var proc=Process.Start(Glimmer.Worker(test,"--desktop IQ4_XS --dependencies-only"))) {
            proc.StandardInput.Close();
            var err=proc.StandardError.ReadToEndAsync();
            string progress;
            while ((progress=proc.StandardOutput.ReadLine())!=null) Console.WriteLine(progress);
            proc.WaitForExit();
            if (proc.ExitCode!=0) Console.WriteLine(err.Result);
            if (Directory.Exists(Path.Combine(test,@"work\studio-install"))) return 5;
            return proc.ExitCode;
        }
    }
}
