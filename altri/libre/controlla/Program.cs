using DocumentFormat.OpenXml; using DocumentFormat.OpenXml.Packaging; using DocumentFormat.OpenXml.Validation;
foreach (var f in Directory.GetFiles(args[0]).OrderBy(x => x)) {
  var n = Path.GetFileName(f);
  try {
    OpenXmlPackage p = f.EndsWith(".xlsx") ? SpreadsheetDocument.Open(f, false) : f.EndsWith(".docx") ? WordprocessingDocument.Open(f, false) : f.EndsWith(".pptx") ? PresentationDocument.Open(f, false) : null;
    if (p == null) continue;
    using (p) {
      var e = new OpenXmlValidator(FileFormatVersions.Office2019).Validate(p).Take(40).ToList();
      if (e.Count == 0) { Console.WriteLine("BUONO " + n); continue; }
      foreach (var g in e.GroupBy(x => x.Id + " " + x.Description.Substring(0, Math.Min(230, x.Description.Length))).Take(5))
        Console.WriteLine("MALE " + n + " | " + g.Count() + " | " + g.First().Part?.Uri + " | " + g.First().Path?.XPath + " | " + g.Key.Replace("\n", " "));
    }
  } catch (Exception ex) { Console.WriteLine("ROTTO " + n + " | " + ex.GetType().Name + " " + ex.Message.Replace("\n", " ")); }
}
