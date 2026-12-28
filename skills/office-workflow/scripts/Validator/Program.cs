using System;
using System.Linq;
using System.Text.Json;
using DocumentFormat.OpenXml;
using DocumentFormat.OpenXml.Packaging;
using DocumentFormat.OpenXml.Validation;

try {
    using var input = Console.OpenStandardInput();
    using OpenXmlPackage doc = args.FirstOrDefault() switch {
        "pptx" => PresentationDocument.Open(input, false),
        "xlsx" => SpreadsheetDocument.Open(input, false),
        "docx" => WordprocessingDocument.Open(input, false),
        _ => throw new ArgumentException()
    };
    if (doc is WordprocessingDocument word && word.MainDocumentPart?.Document?.Body == null) return 2;
    if (doc is PresentationDocument slides && slides.PresentationPart?.Presentation == null) return 2;
    if (doc is SpreadsheetDocument book && book.WorkbookPart?.Workbook == null) return 2;
    var validator = new OpenXmlValidator(FileFormatVersions.Microsoft365);
    var errors = validator.Validate(doc).Take(100).Select(e => new {
        rule = "SDK", id = e.Id, part = e.Part?.Uri.ToString(), path = e.Path?.XPath
    }).ToArray();
    Console.WriteLine(JsonSerializer.Serialize(errors));
    return 0;
} catch (Exception) {
    // Parser errors may contain document content. Never log it.
    return 2;
}
