// Ghost Editor - VEGAS Pro timeline exporter (tested on VEGAS Pro 21).
// Run inside VEGAS: Tools > Scripting > Run Script... > pick this file.
// 1. Pick one or more of YOUR OWN .veg project files.
// 2. Pick the output folder (your style\timelines folder).
// Each project is opened read-only and never saved. For every project it writes
//   <project>_events.csv     every event on every track (start, length, media, take offset, fades, gain)
//   <project>_envelopes.csv  every envelope point (volume, pan ...)
// Close or save your current project first: opening another project replaces it in the window.
using System;
using System.IO;
using System.Text;
using System.Globalization;
using System.Windows.Forms;
using ScriptPortal.Vegas;

public class EntryPoint
{
    static string S(Timecode t) { return (t.ToMilliseconds() / 1000.0).ToString("0.000", CultureInfo.InvariantCulture); }
    static string Q(string s) { return "\"" + (s ?? "").Replace("\"", "\"\"") + "\""; }
    static string F(double d) { return d.ToString("0.####", CultureInfo.InvariantCulture); }

    public void FromVegas(Vegas vegas)
    {
        OpenFileDialog pick = new OpenFileDialog();
        pick.Title = "Pick your own VEGAS projects to export";
        pick.Filter = "VEGAS project (*.veg)|*.veg";
        pick.Multiselect = true;
        if (pick.ShowDialog() != DialogResult.OK) return;

        FolderBrowserDialog dir = new FolderBrowserDialog();
        dir.Description = "Output folder (your style\\timelines folder)";
        if (dir.ShowDialog() != DialogResult.OK) return;
        string outDir = dir.SelectedPath;

        StringBuilder log = new StringBuilder();
        foreach (string p in pick.FileNames)
        {
            try
            {
                vegas.OpenProject(p);
                Project proj = vegas.Project;
                StringBuilder ev = new StringBuilder();
                ev.AppendLine("track_index,track_name,track_kind,track_muted,start_s,end_s,length_s,media,take_name,take_offset_s,fade_in_s,fade_out_s,event_gain,muted,playback_rate");
                StringBuilder env = new StringBuilder();
                env.AppendLine("track_index,track_name,envelope,time_s,value");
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
                    }
                    foreach (Envelope en in t.Envelopes)
                        foreach (EnvelopePoint pt in en.Points)
                            env.AppendLine(string.Join(",", new string[] {
                                t.Index.ToString(), Q(t.Name), en.Type.ToString(), S(pt.X), F(pt.Y) }));
                }
                string name = Path.GetFileNameWithoutExtension(p);
                File.WriteAllText(Path.Combine(outDir, name + "_events.csv"), ev.ToString(), Encoding.UTF8);
                File.WriteAllText(Path.Combine(outDir, name + "_envelopes.csv"), env.ToString(), Encoding.UTF8);
                log.AppendLine("OK  " + name);
            }
            catch (Exception ex)
            {
                log.AppendLine("ERR " + Path.GetFileName(p) + " : " + ex.Message);
            }
        }
        File.WriteAllText(Path.Combine(outDir, "_export_log.txt"), log.ToString(), Encoding.UTF8);
        MessageBox.Show("Done.\n" + log.ToString(), "Ghost Editor - export timeline");
    }
}
