// Build with build.py on Windows. No administrative privileges required by this launcher.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Management;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("Glimmer Workshop")]
[assembly: AssemblyProduct("Glimmer Workshop")]
[assembly: AssemblyVersion("2.0.0.7")]
[assembly: AssemblyFileVersion("2.0.0.7")]
[assembly: AssemblyInformationalVersion("2.0.0-rc.5.2")]

internal sealed class Glimmer : Form {
    const string Github = "https://github.com/RyuNinja00/Glimmer-Assistant";
    const string Guide = Github + "/blob/codex/rc5-validation/docs/SETUP.md";
    const string StableHash = "36FD152FC579B07FC7AD366C6C73DCE1C0B641A1E3BA934181B6F332D2025652";
    internal const string Backup = "Backup-before-2.0.0-rc.5.2.zip";
    const string DesktopUrl = "https://unsloth.ai/download/windows";
    const string ModelUrl = "https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF";
    const string Sample = "Use inspect_cad to measure the original tray lid height in Z. Give the answer in millimeters.";
    internal static readonly string Home = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "GlimmerWorkshop");
    internal static readonly string Python = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
        @".unsloth\studio\unsloth_studio\Scripts\python.exe");
    readonly string root;
    readonly string[] modes = {"IQ4_XS", "IQ3_XXS", "current"};
    readonly ComboBox model = new ComboBox();
    readonly Label status, heading, detail;
    readonly Button go, folder, copy;
    readonly ProgressBar bar;
    readonly CheckBox shortcut;
    internal readonly CheckBox vision;
    readonly LinkLabel desktopLink;
    readonly Button addFiles, results, reddit, activity;
    internal readonly Button restore;
    readonly bool external, upgrade, refreshRestored;
    bool busy, done;
    string Installed {get {return Path.Combine(root,"Glimmer.exe");}}
    string Saved {get {return Path.Combine(root,@"work\studio-install\desktop-choice.txt");}}
    bool Registered {get {return File.Exists(Path.Combine(root,@"work\studio-install\character.json"));}}

    [STAThread]
    public static void Main() {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        bool first;
        using (var mutex = new Mutex(true, @"Local\GlimmerWorkshopSetup", out first)) {
            if (!first) { MessageBox.Show("Glimmer Workshop is already open. Check your taskbar."); return; }
            try { Application.Run(new Glimmer(Home)); }
            catch (Exception) { MessageBox.Show("Glimmer could not start. Open the Windows guide at " + Guide); }
        }
    }

    T Add<T>(T control, string text, int x, int y, int width, int height) where T:Control {
        control.Text = text;
        control.SetBounds(x,y,width,height);
        Controls.Add(control);
        return control;
    }
    void Link(string title, int x, int width, string destination) {
        var link = Add(new LinkLabel(),title,x,537,width,30);
        link.LinkColor = Color.FromArgb(18,84,146);
        link.Click += delegate { Open(destination); };
    }
    void Open(string path) {
        try { Process.Start(new ProcessStartInfo(path) {UseShellExecute=true}); }
        catch { MessageBox.Show(this, "Could not open " + path); }
    }
    internal Glimmer(string installFolder) {
        root = installFolder;
        external = Registered && File.Exists(Installed) &&
            !String.Equals(Path.GetFullPath(Installed),Application.ExecutablePath,StringComparison.OrdinalIgnoreCase);
        upgrade = external && Hash(Installed) != Hash(Application.ExecutablePath);
        Text = "Glimmer Workshop 2.0.0-rc.5.2";
        Font = new Font("Segoe UI",10F);
        BackColor = Color.White;
        ForeColor = Color.FromArgb(25,47,65);
        ClientSize = new Size(606,574);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        heading = Add(new Label(),"Glimmer Workshop",28,20,545,46);
        heading.Font = new Font("Segoe UI",20F,FontStyle.Bold);
        detail = Add(new Label(), Registered ?
            "Start the local helper and open Unsloth Studio. If a task pauses, check the chat for a tool request. Review the action before choosing Allow." :
            "Open Unsloth Studio. Keep the default folder and click Get Started. If Welcome to Unsloth appears, click Skip setup. Leave Unsloth Studio open.",30,75,543,65);
        desktopLink = Add(new LinkLabel(),"Get Unsloth Studio for Windows",30,141,530,27);
        desktopLink.Click += delegate { Open(DesktopUrl); };
        desktopLink.Visible = !Registered || !File.Exists(Python);
        addFiles = Add(new Button(),"Add files",30,141,114,36);
        results = Add(new Button(),"View results",152,141,128,36);
        activity = Add(new Button(),"Activity",288,141,114,36);
        reddit = Add(new Button(),"Reddit settings",410,141,165,36);
        activity.Visible = false;
        activity.Click += delegate {
            try {
                var monitor = Path.Combine(root,@"outputs\Glimmer-Studio\workshop_activity.py");
                Process.Start(new ProcessStartInfo(Path.Combine(Path.GetDirectoryName(Python),"pythonw.exe"),
                    "-I -B \""+monitor+"\""){UseShellExecute=false,WorkingDirectory=root});
            } catch { MessageBox.Show(this,"Could not open Workshop activity. Check the installation folder."); }
        };
        reddit.Visible = false;
        reddit.Click += delegate {
            try {
                var settings = Path.Combine(root,@"outputs\Glimmer-Studio\reddit_auth.py");
                Process.Start(new ProcessStartInfo(Path.Combine(Path.GetDirectoryName(Python),"pythonw.exe"),
                    "-I -B \""+settings+"\""){UseShellExecute=false,WorkingDirectory=root});
            } catch { MessageBox.Show(this,"Could not open Reddit settings. Check the installation folder."); }
        };
        addFiles.Visible = results.Visible = false;
        results.Click += delegate { Open(Path.Combine(root,@"outputs\Glimmer-Studio\Results")); };
        addFiles.Click += delegate {
            try {
                var picker = Path.Combine(root,@"outputs\Glimmer-Studio\bring_files.py");
                Process.Start(new ProcessStartInfo(Path.Combine(Path.GetDirectoryName(Python),"pythonw.exe"),
                    "-I -B \""+picker+"\""){UseShellExecute=false,WorkingDirectory=root});
            } catch { MessageBox.Show(this,"Open your installation folder and copy trusted files into the Workshop Inbox."); }
        };
        Add(new Label(),"Chat model to use when no model is loaded",30,182,540,25);
        Add(model,"",30,210,545,34);
        model.DropDownStyle = ComboBoxStyle.DropDownList;
        model.Items.AddRange(new object[]{"RTX 5070 Ti desktop (16 GB)  -  IQ4_XS  /  15.2 GB download",
            "12 GB cards or lighter option  -  IQ3_XXS  /  11.1 GB download",
            "Use my loaded model  /  no Glimmer model download"});
        int choice = File.Exists(Saved) ? Array.IndexOf(modes,File.ReadAllText(Saved).Trim()) : -1;
        model.SelectedIndex = choice < 0 ? 2 : choice;
        bool userSelected = false;
        model.SelectionChangeCommitted += delegate {userSelected=true;};
        if (choice < 0 && !Registered) Shown += async delegate {
            int detected = await Task.Run(() => DetectCard());
            if (!IsDisposed && !busy && !done && !userSelected && !model.Focused && model.SelectedIndex == 2 && detected != 2)
                model.SelectedIndex = detected;
        };
        Add(new Label(),Registered ?
            "An already loaded model always takes priority. To change it, unload it in Unsloth Studio first." :
            "Setup adds a local helper, Chromium and CAD tools. It asks before installing missing Node.js or Python. An already loaded model takes priority.",30,253,545,63);
        bool addVision = !Registered || (upgrade && Hash(Installed).Replace("-","")==StableHash);
        vision = Add(new CheckBox(), !addVision ?
            "Set up or check Qwen vision on CPU (up to 1.93 GB)" :
            "Include on-demand Qwen vision on CPU (1.93 GB from Hugging Face)",30,315,545,28);
        vision.Checked = addVision;
        shortcut = Add(new CheckBox(),"Add a Glimmer Workshop shortcut to my desktop",30,347,540,28);
        shortcut.Checked = !Registered;
        status = Add(new Label(),Registered ? "Ready to start." :
            "Workshop requests SafeSearch off by default. Keep this window open until setup finishes.",30,388,545,59);
        bar = Add(new ProgressBar(),"",30,450,545,5);
        go = Add(new Button(),Registered ? "Start Glimmer" : "Set up Glimmer",30,473,175,43);
        go.FlatStyle = FlatStyle.Flat;
        go.BackColor = Color.FromArgb(13,88,110);
        go.ForeColor = Color.White;
        go.Click += async delegate { await Start(); };
        restore = Add(new Button(),"Restore previous",387,473,188,43);
        restore.Visible = external && File.Exists(Path.Combine(root,Backup));
        refreshRestored = upgrade && File.Exists(Path.Combine(root,Backup));
        if (refreshRestored) restore.Text = "Refresh tools";
        restore.Click += async delegate { await SwitchBuild(true); };
        if (upgrade) {
            go.Text = "Update Glimmer";
            detail.Text = "Update the original 1.6.3 or public RC5 app. Glimmer checks and backs up changed files. Your projects, settings and models stay in place.";
            model.Enabled = shortcut.Enabled = false;
            status.Text = refreshRestored ?
                "After a restore, open Unsloth Studio and refresh tools if needed. To retry an interrupted update, close Workshop and choose Update Glimmer." :
                "Close Workshop before updating. Other versions and locally edited release files cannot be replaced here.";
        }
        folder = Add(new Button(),"Open folder",219,473,155,43);
        folder.Visible = Directory.Exists(root);
        folder.Click += delegate { Open(done ? Path.Combine(root,@"outputs\Glimmer-Studio") : root); };
        copy = Add(new Button(),"Copy first question",387,473,188,43);
        copy.Visible = false;
        copy.Click += delegate {
            try { Clipboard.SetText(Sample); copy.Text = "Copied"; }
            catch { MessageBox.Show(this,Sample); }
        };
        Link("Setup help",30,105,Guide);
        Link("Chat model",148,110,ModelUrl);
        Link("Qwen model",270,115,"https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF");
        Link("Source and privacy",398,178,Github + "/tree/codex/rc5-validation#what-gets-installed");
        FormClosing += delegate(object sender,FormClosingEventArgs e) {
            if (busy && e.CloseReason == CloseReason.UserClosing) {
                e.Cancel = true;
                MessageBox.Show(this,"A setup step is still running. You can minimize this window.");
            }
        };
        AutoScaleDimensions = new SizeF(96F,96F);
        AutoScaleMode = AutoScaleMode.Dpi;
    }

    internal static int Card(string name) {
        if (name.Trim().Equals("NVIDIA GeForce RTX 5070 Ti",StringComparison.OrdinalIgnoreCase)) return 0;
        if (name.Trim().Equals("NVIDIA GeForce RTX 4070 Ti",StringComparison.OrdinalIgnoreCase)) return 1;
        return 2;
    }
    static int DetectCard() {
        try {
            using(var query = new ManagementObjectSearcher("SELECT Name FROM Win32_VideoController"))
            using(var cards = query.Get()) {
                int result = 2;
                foreach (ManagementObject card in cards) result = Math.Min(result,Card(Convert.ToString(card["Name"])));
                return result;
            }
        } catch { return 2; }
    }
    static string Hash(string file) {
        using(var f=File.OpenRead(file))
        using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(f));
    }

    internal static void Extract(string destination) {
        if (Directory.Exists(destination)) {
            var launcher = Path.Combine(destination,"Glimmer.exe");
            if ((File.GetAttributes(destination) & FileAttributes.ReparsePoint) != 0 ||
                !File.Exists(launcher) || Hash(launcher) != Hash(Application.ExecutablePath))
                throw new InvalidOperationException("Existing installation found. Open the original Glimmer.exe or see Setup help for updates. Nothing was replaced.");
            return;
        }
        string temp = destination+"-"+Guid.NewGuid().ToString("N");
        Directory.CreateDirectory(temp);
        using (var data = Assembly.GetExecutingAssembly().GetManifestResourceStream("Workshop.zip"))
        using (var zip = new ZipArchive(data,ZipArchiveMode.Read)) {
            foreach(var entry in zip.Entries) {
                string target = Path.GetFullPath(Path.Combine(temp,entry.FullName));
                if (!target.StartsWith(temp+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)
                    || entry.FullName.Contains(":")) throw new InvalidDataException();
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                entry.ExtractToFile(target);
            }
        }
        File.Copy(Application.ExecutablePath,Path.Combine(temp,"Glimmer.exe"));
        Directory.Move(temp,destination);
    }

    void CreateShortcut() {
        string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        string path = Path.Combine(desktop,"Glimmer Workshop.lnk");
        if (String.IsNullOrEmpty(desktop) || File.Exists(path)) {
            MessageBox.Show(this,"No desktop shortcut was added. Keep using this app or open " + Installed);
            return;
        }
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link = shell.CreateShortcut(path);
        link.TargetPath = Installed;
        link.WorkingDirectory = root;
        link.Save();
    }

    internal static ProcessStartInfo Worker(string directory, string flags) {
        return new ProcessStartInfo(Python,"-I -B -u -X utf8 \""+Path.Combine(directory,@"work\install.py")+"\" "+flags) {
            WorkingDirectory=directory, CreateNoWindow=true, UseShellExecute=false, RedirectStandardOutput=true,
            RedirectStandardError=true, RedirectStandardInput=true, StandardOutputEncoding=Encoding.UTF8,
            StandardErrorEncoding=Encoding.UTF8
        };
    }
    // The text assistant is already installed. Optional vision failures must not
    // invalidate the registration, the text model or the 1.6.3 rollback.
    internal async Task<string> SetupVision() {
        if (!vision.Checked) return "";
        status.Text = "Checking Qwen vision files...";
        bar.Style = ProgressBarStyle.Marquee;
        string reason = "Check Unsloth Studio and your internet connection.";
        try {
            var job = Worker(root,"");
            job.Arguments = "-I -B -u -X utf8 \""+Path.Combine(root,@"work\qwen_setup.py")+"\" --download";
            using (var proc = Process.Start(job)) {
                proc.StandardInput.Close();
                Task<string> errors = proc.StandardError.ReadToEndAsync();
                string line, last = "";
                while ((line = await proc.StandardOutput.ReadLineAsync()) != null) {
                    if (line.Length > 0) status.Text = last = line;
                }
                string error = (await errors).Trim();
                proc.WaitForExit();
                if (proc.ExitCode == 0 && last.Length > 0) return last;
                if (error.Length > 0 && error.Length < 220 && !error.Contains("Traceback")) reason = error;
            }
        } catch (Exception) {
            reason = "Check the installation folder and available disk space.";
        } finally {
            bar.Style = ProgressBarStyle.Blocks;
        }
        MessageBox.Show(this,reason+"\n\nChat is still available. Reopen the installed app, select Set up or check Qwen vision, then click Start Glimmer.",
                        "Qwen vision setup paused",MessageBoxButtons.OK,MessageBoxIcon.Information);
        return "Qwen setup paused. You can retry from the installed app.";
    }
    async Task SwitchBuild(bool undo) {
        if (busy) return;
        bool refresh = undo && refreshRestored;
        bool refreshPending = false;
        string message = refresh ? "Check the restored installation and refresh its tools in Unsloth Studio?" :
            undo ? "Restore the previous app from the local backup? If Unsloth Studio is open, Glimmer will check the restored tools." :
            "Install 2.0.0-rc.5.2 here? Glimmer saves changed files in "+Backup+". Keep this download to restore them.";
        if (MessageBox.Show(this,message,Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question,
                            MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
        busy = true;
        go.Enabled = restore.Enabled = vision.Enabled = false;
        string visionNote = "";
        status.Text = refresh ? "Refreshing the restored tools..." : "Checking release files and backup...";
        string stage = Path.Combine(Path.GetTempPath(),"Glimmer-"+Guid.NewGuid().ToString("N"));
        bool finished = false;
        try {
            await Task.Run(delegate { Extract(stage); });
            var job = Worker(stage,"");
            job.Arguments = "-I -B -X utf8 \""+Path.Combine(stage,@"work\windows\update.py")+"\" "+
                (refresh?"refresh":undo?"restore-desktop":"update")+" \""+root+"\"";
            using (var proc = Process.Start(job)) {
                proc.StandardInput.Close();
                Task<string> errors = proc.StandardError.ReadToEndAsync();
                await proc.StandardOutput.ReadToEndAsync();
                string error = (await errors).Trim();
                proc.WaitForExit();
                if (undo && proc.ExitCode == 21) {
                    MessageBox.Show(this,(refresh ? "" : "Previous app files restored. ")+
                        "The restored tools have not been verified. "+(error.Length>0 && error.Length<200 ? error : "")+
                        "\n\nTo retry, reopen this download and choose Refresh tools.",Text,
                        MessageBoxButtons.OK,MessageBoxIcon.Information);
                    refreshPending = true;
                } else if (proc.ExitCode != 0) {
                    status.Text = "Switch paused. Keep the previous files and backup.";
                    MessageBox.Show(this,error.Length>0 && error.Length<400 ? error : "See Setup help and retry.", Text,
                                    MessageBoxButtons.OK, MessageBoxIcon.Warning);
                } else finished = true;
            }
            if (finished && !undo) visionNote = await SetupVision();
        } catch {
            status.Text = "Could not switch builds. Check Unsloth Studio and folder permissions.";
        } finally {
            try { if (Directory.Exists(stage)) Directory.Delete(stage,true); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
            busy = false;
            go.Enabled = restore.Enabled = vision.Enabled = true;
        }
        if (refreshPending) { Close(); return; }
        if (finished) {
            MessageBox.Show(this, (undo ? "Previous app and tools verified. " : "Update verified. ")+
                (visionNote.Length > 0 ? visionNote+"\n\n" : "")+
                "Open your installed Glimmer Workshop shortcut and start a new chat in Unsloth Studio.",
                Text, MessageBoxButtons.OK, MessageBoxIcon.Information);
            Close();
        }
    }
    async Task Start() {
        if (done) { Close(); return; }
        if (upgrade) { await SwitchBuild(false); return; }
        if (!File.Exists(Python)) {
            status.Text = "In Unsloth Studio, click Get Started. Wait for chat, then click Set up Glimmer again.";
            if (MessageBox.Show(this,"Open the official Unsloth Studio download page?",Text,MessageBoxButtons.YesNo)==DialogResult.Yes) Open(DesktopUrl);
            return;
        }
        busy = true;
        go.Enabled = model.Enabled = shortcut.Enabled = restore.Enabled = vision.Enabled = false;
        status.Text = "Preparing your private Glimmer folder...";
        bar.Style = ProgressBarStyle.Marquee;
        try {
            await Task.Run(delegate { Extract(root); });
            folder.Visible = true;
            string mode = modes[model.SelectedIndex];
            bool kept = false;
            using(var process = Process.Start(Worker(root,"--desktop "+mode))) {
                Task<string> errors = process.StandardError.ReadToEndAsync();
                string line;
                while ((line = await process.StandardOutput.ReadLineAsync()) != null) {
                    if (line.StartsWith("CONFIRM ")) {
                        bool accept = MessageBox.Show(this,line.Substring(8),Text,MessageBoxButtons.YesNo,
                            MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes;
                        process.StandardInput.WriteLine(accept ? "yes" : "no");
                    } else if (line.Length > 0) {
                        if (line.StartsWith("Keeping the model") || line.StartsWith("A model was loaded")) kept = true;
                        status.Text = line;
                    }
                }
                string error = (await errors).Trim();
                process.WaitForExit();
                if (process.ExitCode != 0) {
                    if (error.Length == 0 || error.Length > 450 || error.Contains("Traceback"))
                        error = "Setup could not finish. Check the Setup help link and retry from this window.";
                    MessageBox.Show(this,error,Text,MessageBoxButtons.OK,MessageBoxIcon.Information);
                    status.Text = "Setup paused. Review Setup help, then try again.";
                    return;
                }
            }
            string visionNote = await SetupVision();
            done = true;
            if (!kept || mode=="current") {
                try { File.WriteAllText(Saved,mode); }
                catch { MessageBox.Show(this,"Ready. Choose your model again next time."); }
            }
            if (shortcut.Checked) {
                try { CreateShortcut(); }
                catch { MessageBox.Show(this,"Ready. Shortcut unavailable. Keep using this app or open " + Installed); }
            }
            heading.Text = "Workshop is ready";
            desktopLink.Visible = false;
            addFiles.Visible = results.Visible = reddit.Visible = activity.Visible = true;
            detail.Text = "In Unsloth Studio open More > Assistants > Glimmer Workshop. Start a new chat and paste the first question. Check the chat for tool requests.";
            status.Text = (visionNote.Length > 0 ? visionNote+"\n" : (kept ? "Kept your loaded model. " : "")) +
                "All 27 tools found. Check for an inspect_cad call and 5.2 mm in the reply.";
            restore.Visible = false;
            copy.Visible = true;
            folder.Text = "Open my files";
        } catch (InvalidOperationException ex) {
            MessageBox.Show(this,ex.Message);
            status.Text = "Open Setup help to continue.";
        } catch {
            status.Text = "Could not finish setup. Check folder permissions and disk space, then use Setup help.";
        } finally {
            busy = false;
            go.Enabled = true;
            go.Text = done ? "Close" : "Try again";
            model.Enabled = shortcut.Enabled = vision.Enabled = !done;
            restore.Enabled = !done;
            bar.Style = ProgressBarStyle.Blocks;
            bar.Value = done ? 100 : 0;
        }
    }
}
