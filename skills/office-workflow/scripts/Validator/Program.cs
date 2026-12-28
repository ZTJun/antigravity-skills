using System;
using System.Linq;
using System.Text.Json;
using DocumentFormat.OpenXml;
using DocumentFormat.OpenXml.Packaging;
using DocumentFormat.OpenXml.Validation;

try {
    using var doc = WordprocessingDocument.Open(Console.OpenStandardInput(), false);
    if (doc.MainDocumentPart?.Document?.Body == null) return 2;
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
