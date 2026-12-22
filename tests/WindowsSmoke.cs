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
