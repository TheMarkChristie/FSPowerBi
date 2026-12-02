// Research tool: run DAX against the model open in Power BI Desktop (local Analysis Services) and print results.
// usage: daxrun <port> <file>   file lines:  name|DAX query    (blank lines and # comments ignored)
using System;
using System.IO;
using Microsoft.AnalysisServices.AdomdClient;
class P {
  static int Main(string[] a) {
    string port = a[0];
    var cs = $"Data Source=localhost:{port};";
    using var c = new AdomdConnection(cs);
    c.Open();
    string cat = null;
    using (var cmd = new AdomdCommand("SELECT [CATALOG_NAME] FROM $SYSTEM.DBSCHEMA_CATALOGS", c))
    using (var r = cmd.ExecuteReader()) { if (r.Read()) cat = r.GetString(0); }
    c.ChangeDatabase(cat);
    Console.WriteLine("# connected, model: " + cat);
    foreach (var raw in File.ReadAllLines(a[1])) {
      var line = raw.Trim();
      if (line.Length == 0 || line.StartsWith("#")) continue;
      int i = line.IndexOf('|');
      string name = line.Substring(0, i), dax = line.Substring(i + 1);
      try {
        using var cmd = new AdomdCommand(dax, c);
        cmd.CommandTimeout = 300;
        using var r = cmd.ExecuteReader();
        int n = 0;
        var sb = new System.Text.StringBuilder();
        while (r.Read() && n < 40) {
          var vals = new string[r.FieldCount];
          for (int k = 0; k < r.FieldCount; k++) vals[k] = r.IsDBNull(k) ? "(blank)" : Convert.ToString(r.GetValue(k), System.Globalization.CultureInfo.InvariantCulture);
          sb.Append(string.Join(" ; ", vals)).Append(" || ");
          n++;
        }
        Console.WriteLine(name + "\t" + (n == 0 ? "(no rows)" : sb.ToString().TrimEnd(' ', '|')));
      } catch (Exception e) {
        var m = e.Message.Replace("\r", " ").Replace("\n", " ");
        Console.WriteLine(name + "\tERROR: " + (m.Length > 260 ? m.Substring(0, 260) : m));
      }
    }
    return 0;
  }
}
