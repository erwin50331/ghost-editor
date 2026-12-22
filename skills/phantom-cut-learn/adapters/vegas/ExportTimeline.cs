// Phantom Cut - VEGAS Pro timeline exporter (tested on VEGAS Pro 21).
// Run inside VEGAS: Tools > Scripting > Run Script... > pick this file.
// 1. Pick one or more of YOUR OWN .veg project files.
// 2. Pick the output folder (your style\timelines folder).
// Each project is opened read-only and never saved. For every project it writes
//   <project>_events.csv     every event on every track (start, length, media, take offset, fades, gain)
//   <project>_envelopes.csv  every envelope point (volume, pan ...)
//   <project>_text.csv       every Titles & Text event: words, font, size, colours, position
// Without windows (an AI assistant runs it): set the environment variables PHANTOM_PROJECTS (full paths, separated by |)
// and PHANTOM_OUT (an existing folder), then start  vegas210.exe -SCRIPT:"<this file>". It is finished when
// _export_log.txt appears in that folder.
// Close or save your current project first: opening another project replaces it in the window.
using System;
using System.IO;
using System.Text;
using System.Globalization;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using ScriptPortal.Vegas;

public class EntryPoint
{
    static string S(Timecode t) { return (t.ToMilliseconds() / 1000.0).ToString("0.000", CultureInfo.InvariantCulture); }
    static string Q(string s) { return "\"" + (s ?? "").Replace("\"", "\"\"") + "\""; }
    static string F(double d) { return d.ToString("0.####", CultureInfo.InvariantCulture); }

    public void FromVegas(Vegas vegas)
    {
        string envProjects = Environment.GetEnvironmentVariable("PHANTOM_PROJECTS"), envOut = Environment.GetEnvironmentVariable("PHANTOM_OUT");
        if (!string.IsNullOrEmpty(envProjects) && !string.IsNullOrEmpty(envOut))
        {
            Export(vegas, envProjects.Split('|'), envOut);
            return;
        }
        OpenFileDialog pick = new OpenFileDialog();
        pick.Title = "Pick your own VEGAS projects to export";
        pick.Filter = "VEGAS project (*.veg)|*.veg";
        pick.Multiselect = true;
        if (pick.ShowDialog() != DialogResult.OK) return;

        FolderBrowserDialog dir = new FolderBrowserDialog();
        dir.Description = "Output folder (your style\\timelines folder)";
        if (dir.ShowDialog() != DialogResult.OK) return;
        MessageBox.Show("Done.\n" + Export(vegas, pick.FileNames, dir.SelectedPath), "Phantom Cut - export timeline");
    }

    // ---------- text ----------

    static OFXEffect Titles(Take tk)
    {
        if (tk == null || tk.Media == null || !tk.Media.IsGenerated() || tk.Media.Generator == null) return null;
        try
        {
            if (!tk.Media.Generator.IsOFX) return null;
            OFXEffect fx = tk.Media.Generator.OFXEffect;
            return fx.FindParameterByName("Text") is OFXStringParameter ? fx : null;
        }
        catch { return null; }
    }
    static string Num(OFXEffect fx, string n) { OFXDoubleParameter p = fx.FindParameterByName(n) as OFXDoubleParameter; return p == null ? "" : F(p.Value); }
    static string Col(OFXEffect fx, string n)
    {
        OFXRGBAParameter p = fx.FindParameterByName(n) as OFXRGBAParameter;
        return p == null ? "" : F(p.Value.R) + " " + F(p.Value.G) + " " + F(p.Value.B) + " " + F(p.Value.A);
    }
    static string Bool(OFXEffect fx, string n) { OFXBooleanParameter p = fx.FindParameterByName(n) as OFXBooleanParameter; return p == null ? "" : p.Value.ToString(); }
    static string Loc(OFXEffect fx, bool y) { OFXDouble2DParameter p = fx.FindParameterByName("Location") as OFXDouble2DParameter; return p == null ? "" : F(y ? p.Value.Y : p.Value.X); }

    static string TextRow(Track t, TrackEvent e, OFXEffect fx)
    {
        string rtf = ((OFXStringParameter)fx.FindParameterByName("Text")).Value ?? "";
        Match font = Regex.Match(rtf, @"\\f0[^ ;{}]*(?:\\[a-z]+-?\d* ?)* ?([^;{}\\]+);"), size = Regex.Match(rtf, @"\\fs(\d+)");
        string half = size.Success ? size.Groups[1].Value : "";
        string plain = "";
        try { using (RichTextBox box = new RichTextBox()) { box.Rtf = rtf; plain = box.Text.Replace("\r", "").Replace("\n", "|"); } }
        catch { plain = rtf; }
        return string.Join(",", new string[] {
            t.Index.ToString(), Q(t.Name), S(e.Start), S(e.Length), Q(plain), Q(font.Success ? font.Groups[1].Value.Trim() : ""),
            half == "" ? "" : F(double.Parse(half, CultureInfo.InvariantCulture) / 2), Regex.IsMatch(rtf, @"\\b(?![a-z0-9])").ToString(),
            Num(fx, "Scale"), Loc(fx, false), Loc(fx, true), Q(Col(fx, "TextColor")), Num(fx, "OutlineWidth"), Q(Col(fx, "OutlineColor")),
            Bool(fx, "ShadowEnable"), Q(Col(fx, "Background")) });
    }

    // ---------- export ----------

    static string Export(Vegas vegas, string[] projects, string outDir)
    {
        StringBuilder log = new StringBuilder();
        foreach (string p in projects)
        {
            try
            {
                vegas.OpenProject(p);
                Project proj = vegas.Project;
                StringBuilder ev = new StringBuilder();
                ev.AppendLine("track_index,track_name,track_kind,track_muted,start_s,end_s,length_s,media,take_name,take_offset_s,fade_in_s,fade_out_s,event_gain,muted,playback_rate");
                StringBuilder env = new StringBuilder();
                env.AppendLine("track_index,track_name,envelope,time_s,value");
                StringBuilder txt = new StringBuilder();
                txt.AppendLine("track_index,track_name,start_s,length_s,text,font,size_pt,bold,scale,x,y,color_rgba,outline,outline_rgba,shadow,background_rgba");
                foreach (Track t in proj.Tracks)
                {
                    string kind = t.IsAudio() ? "audio" : "video";
                    foreach (TrackEvent e in t.Events)
                    {
                        Take tk = e.ActiveTake;
                        string media = "", takeName = "", off = "0";
                        if (tk != null)
                        {
                            takeName = tk.Name;
                            off = S(tk.Offset);
                            if (tk.Media != null)
                                media = tk.Media.IsGenerated() ? "[generated] " + tk.Media.FilePath : tk.MediaPath;
                        }
                        ev.AppendLine(string.Join(",", new string[] {
                            t.Index.ToString(), Q(t.Name), kind, t.Mute.ToString(),
                            S(e.Start), S(e.End), S(e.Length), Q(media), Q(takeName), off,
                            S(e.FadeIn.Length), S(e.FadeOut.Length), F(e.FadeIn.Gain), e.Mute.ToString(), F(e.PlaybackRate) }));
                        OFXEffect fx = Titles(tk);
                        if (fx != null)
                            try { txt.AppendLine(TextRow(t, e, fx)); }
                            catch (Exception ex) { log.AppendLine("text at " + S(e.Start) + " s skipped: " + ex.Message); }
                    }
                    foreach (Envelope en in t.Envelopes)
                        foreach (EnvelopePoint pt in en.Points)
                            env.AppendLine(string.Join(",", new string[] {
                                t.Index.ToString(), Q(t.Name), en.Type.ToString(), S(pt.X), F(pt.Y) }));
                }
                string name = Path.GetFileNameWithoutExtension(p);
                File.WriteAllText(Path.Combine(outDir, name + "_events.csv"), ev.ToString(), Encoding.UTF8);
                File.WriteAllText(Path.Combine(outDir, name + "_envelopes.csv"), env.ToString(), Encoding.UTF8);
                File.WriteAllText(Path.Combine(outDir, name + "_text.csv"), txt.ToString(), Encoding.UTF8);
                log.AppendLine("OK  " + name);
            }
            catch (Exception ex)
            {
                log.AppendLine("ERR " + Path.GetFileName(p) + " : " + ex.Message);
            }
        }
        File.WriteAllText(Path.Combine(outDir, "_export_log.txt"), log.ToString(), Encoding.UTF8);
        return log.ToString();
    }
}
