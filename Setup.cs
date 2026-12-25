using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;
using System.Diagnostics;
using System.Drawing;
using System.Threading.Tasks;
class Setup : Form {
    string target=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","AirControl");
    Button start=new Button();
    ProgressBar bar=new ProgressBar();
    Label details=new Label();
    bool busy=false,done=false;
    static void Extract(string dest, IProgress<int> progress){
        using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"))
        using(var z=new ZipArchive(s,ZipArchiveMode.Read)){
            int i=0;
            foreach(var e in z.Entries){
                string f=Path.GetFullPath(Path.Combine(dest,e.FullName));
                if(!f.StartsWith(Path.GetFullPath(dest)+Path.DirectorySeparatorChar))throw new IOException();
                Directory.CreateDirectory(Path.GetDirectoryName(f));
                if(e.Name!="")e.ExtractToFile(f,true);
                if(++i%8==0 && progress!=null)progress.Report(i*100/z.Entries.Count);
            }
        }
    }
    Setup(){
        Text="AIR CONTROL    /    SETUP";
        ClientSize=new Size(520,265);
        StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;
        BackColor=Color.FromArgb(17,21,27);
        ForeColor=Color.White;
        Font=new Font("Segoe UI",10);
        Controls.Add(new Label{Text="A I R   /   C O N T R O L",Font=new Font("Segoe UI",21,FontStyle.Bold),Bounds=new Rectangle(28,22,460,54)});
        details.Text="Установка для текущего пользователя\n"+target+"\nБудет создан ярлык в меню «Пуск».";
        details.SetBounds(32,84,465,78);
        bar.SetBounds(32,169,454,6);
        start.SetBounds(285,194,201,44);
        start.FlatStyle=FlatStyle.Flat;
        start.BackColor=Color.FromArgb(137,224,255);
        start.ForeColor=Color.Black;
        start.Text="Установить";
        Controls.AddRange(new Control[]{details,start,bar});
        FormClosing+=(o,e)=>e.Cancel=busy;
        start.Click+=async (o,e)=>{
            if(done){Process.Start(Path.Combine(target,"AirControl.exe"));Close();return;}
            if(Directory.Exists(target) && MessageBox.Show("Обновить программу в указанной папке? Перед обновлением выйдите из AIR CONTROL через трей.",Text,MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
            busy=true;
            start.Enabled=false;
            try{
                var p=new Progress<int>(v=>bar.Value=v);
                await Task.Run(()=>Extract(target,p));
                dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                dynamic link=shell.CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"AIR CONTROL.lnk"));
                link.TargetPath=Path.Combine(target,"AirControl.exe");
                link.WorkingDirectory=target;
                link.Save();
                bar.Value=100;
                details.Text="Готово. Управление при запуске выключено.\nF8 — аварийная остановка.";
                start.Text="Запустить";
                done=true;
            }catch(Exception x){MessageBox.Show(x.Message,Text);}
            start.Enabled=true;
            busy=false;
        };
    }
    [STAThread] static void Main(string[] args){
        if(args.Length==1 && args[0]=="--test"){
            string path=Path.Combine(Environment.CurrentDirectory,"setup-test");
            if(Directory.Exists(path))Environment.Exit(2);
            Extract(path,null);
            return;
        }
        Application.EnableVisualStyles();
        Application.Run(new Setup());
    }
}
