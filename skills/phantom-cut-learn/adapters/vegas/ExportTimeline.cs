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
// _export_log.txt appears in that folder. If media files are missing, VEGAS still asks what to do and waits:
// choose "Ignore all missing files and leave them offline". The export is complete without them.
// Close or save your current project first: opening another project replaces it in the window.
using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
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

    // Name of the font the text uses. Chinese, Japanese and Korean names are written as \'xx bytes or \uN characters.
    static string FontName(string rtf, string plain)
    {
        // fonts in the order the text uses them; Chinese, Japanese or Korean words that start with a digit or a Latin letter
        // begin in another font, so there the first font made for these scripts counts
        string number = null, cjk = null;
        foreach (Match m in Regex.Matches(rtf, @"(?<!\{)\\f(\d+)(?![0-9a-z])"))
        {
            string n = m.Groups[1].Value;
            if (number == null) number = n;
            if (cjk == null && Regex.IsMatch(rtf, @"\{\\f" + n + @"(?:\\[a-z]+-?\d* ?)*?\\fcharset(?:128|129|134|136)(?!\d)")) cjk = n;
        }
        if (cjk != null && Regex.IsMatch(plain, @"[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF]")) number = cjk;
        int at = rtf.IndexOf(@"{\f" + (number ?? "0") + @"\", StringComparison.Ordinal);
        if (at < 0) at = rtf.IndexOf(@"{\f0", StringComparison.Ordinal);
        if (at < 0) return "";
        int codepage = 1252, skip = 0, depth = 0;
        StringBuilder name = new StringBuilder();
        List<byte> bytes = new List<byte>();
        foreach (Match m in Regex.Matches(rtf.Substring(at + 1), @"\\'([0-9a-fA-F]{2})|\\u(-?\d+) ?|\\([a-z]+)(-?\d*) ?|\\\*|[{};]|[^\\{};\r\n]"))
        {
            string t = m.Value;
            if (t == "{") { depth++; continue; }
            if (t == "}") { if (depth-- == 0) break; continue; }
            if (depth > 0 || t == @"\*") continue;            // {\*\falt ...}: another name for the same font
            if (t == ";") break;
            if (m.Groups[3].Success)
            {
                if (m.Groups[3].Value == "fcharset")
                    switch (m.Groups[4].Value) { case "128": codepage = 932; break; case "129": codepage = 949; break; case "134": codepage = 936; break; case "136": codepage = 950; break; }
                continue;
            }
            if (m.Groups[2].Success)
            {
                Flush(bytes, name, codepage);
                name.Append((char)(int.Parse(m.Groups[2].Value, CultureInfo.InvariantCulture) & 0xFFFF)); skip = 1;
                continue;
            }
            if (skip > 0) { skip--; continue; }               // the stand-in character after \uN
            if (m.Groups[1].Success) { bytes.Add(Convert.ToByte(m.Groups[1].Value, 16)); continue; }
            if (codepage != 1252 && HalfCharacter(bytes)) { bytes.Add((byte)t[0]); continue; }   // second byte can be a plain letter
            Flush(bytes, name, codepage); name.Append(t);
        }
        Flush(bytes, name, codepage);
        return name.ToString().Trim();
    }
    static bool HalfCharacter(List<byte> bytes)
    {
        bool open = false;
        foreach (byte b in bytes) open = !open && b >= 0x81;
        return open;
    }
    static void Flush(List<byte> bytes, StringBuilder name, int codepage)
    {
        if (bytes.Count > 0) name.Append(Encoding.GetEncoding(codepage).GetString(bytes.ToArray()));
        bytes.Clear();
    }

    // Where the text really is in the finished picture: its own position, moved by the event's Pan/Crop and by Track Motion.
    // screen_x and screen_y are the point the text is aligned to: its left edge when align is left. screen_scale multiplies size_pt.
    static string OnScreen(TrackEvent e, OFXEffect fx)
    {
        try
        {
            OFXDouble2DParameter p = fx.FindParameterByName("Location") as OFXDouble2DParameter;
            VideoEvent ve = e as VideoEvent;
            if (p == null || ve == null) return ",,,";
            double pw = ve.Project.Video.Width, ph = ve.Project.Video.Height, w = pw, h = ph;
            VideoStream vs = ve.ActiveTake.MediaStream as VideoStream;
            if (vs != null && vs.Width > 0 && vs.Height > 0) { w = vs.Width; h = vs.Height; }
            double x = p.Value.X, y = p.Value.Y, scale = 1, turn = 0;
            if (ve.VideoMotion.Keyframes.Count > 0)
            {
                // an animated title: the keyframe nearest the middle, where it is held, not the first one, where it starts to grow
                double middle = e.Length.ToMilliseconds() / 2, best = double.MaxValue;
                VideoMotionKeyframe k = ve.VideoMotion.Keyframes[0];
                foreach (VideoMotionKeyframe q in ve.VideoMotion.Keyframes)
                {
                    double far = Math.Abs(q.Position.ToMilliseconds() - middle);
                    if (far < best) { best = far; k = q; }
                }
                double ax = k.TopRight.X - k.TopLeft.X, ay = k.TopRight.Y - k.TopLeft.Y;      // the crop frame's own axes, y down
                double bx = k.BottomLeft.X - k.TopLeft.X, by = k.BottomLeft.Y - k.TopLeft.Y;
                double dx = x * w - k.TopLeft.X, dy = (1 - y) * h - k.TopLeft.Y;
                double aa = ax * ax + ay * ay, bb = bx * bx + by * by;
                if (aa > 0 && bb > 0)
                {
                    x = (dx * ax + dy * ay) / aa; y = 1 - (dx * bx + dy * by) / bb;
                    scale = h / Math.Sqrt(bb); turn = k.Rotation * 180 / Math.PI;
                }
            }
            VideoTrack vt = ve.Track as VideoTrack;
            if (vt != null && vt.TrackMotion.MotionKeyframes.Count > 0)
            {
                TrackMotionKeyframe m = vt.TrackMotion.MotionKeyframes[0];
                x = 0.5 + (x - 0.5) * m.Width / pw + m.PositionX / pw; y = 0.5 + (y - 0.5) * m.Height / ph + m.PositionY / ph;
                scale *= m.Height / ph;
            }
            return F(x) + "," + F(y) + "," + F(scale) + "," + F(turn);
        }
        catch { return ",,,"; }
    }

    static string Align(OFXEffect fx)
    {
        OFXChoiceParameter p = fx.FindParameterByName("Alignment") as OFXChoiceParameter;
        if (p == null || p.Value == null) return "";
        for (int i = 0; i < p.Choices.Length; i++)
            if (p.Choices[i].Name == p.Value.Name) return i % 3 == 0 ? "left" : i % 3 == 1 ? "center" : "right";
        return "";
    }
    static bool Animated(TrackEvent e) { VideoEvent ve = e as VideoEvent; return ve != null && ve.VideoMotion.Keyframes.Count > 1; }

    static string TextRow(Track t, TrackEvent e, OFXEffect fx)
    {
        string rtf = ((OFXStringParameter)fx.FindParameterByName("Text")).Value ?? "";
        Match size = Regex.Match(rtf, @"\\fs(\d+)");
        string half = size.Success ? size.Groups[1].Value : "";
        string plain = "";
        try { using (RichTextBox box = new RichTextBox()) { box.Rtf = rtf; plain = box.Text.Replace("\r", "").Replace("\n", "|"); } }
        catch { plain = rtf; }
        return string.Join(",", new string[] {
            t.Index.ToString(), Q(t.Name), S(e.Start), S(e.Length), Q(plain), Q(FontName(rtf, plain)),
            half == "" ? "" : F(double.Parse(half, CultureInfo.InvariantCulture) / 2), Regex.IsMatch(rtf, @"\\b(?![a-z0-9])").ToString(),
            Num(fx, "Scale"), Loc(fx, false), Loc(fx, true), Q(Col(fx, "TextColor")), Num(fx, "OutlineWidth"), Q(Col(fx, "OutlineColor")),
            Bool(fx, "ShadowEnable"), Q(Col(fx, "Background")), OnScreen(e, fx), Align(fx), Animated(e).ToString() });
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
                txt.AppendLine("track_index,track_name,start_s,length_s,text,font,size_pt,bold,scale,x,y,color_rgba,outline,outline_rgba,shadow,background_rgba,screen_x,screen_y,screen_scale,rotation_deg,align,animated");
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
                            off = (tk.Offset.ToMilliseconds() * e.PlaybackRate / 1000.0).ToString("0.000", CultureInfo.InvariantCulture);   // VEGAS counts Offset at the event's own speed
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
