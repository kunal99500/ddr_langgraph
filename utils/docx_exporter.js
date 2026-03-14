const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  HeadingLevel, AlignmentType, BorderStyle, WidthType, ShadingType,
  LevelFormat, PageNumber, Header, Footer, PageBreak
} = require('docx');
const fs = require('fs');

// ─── Colour palette ───────────────────────────────────────────────────────────
const NAVY   = "1B3A6B";
const TEAL   = "1A7D8C";
const LIGHT  = "F0F4F8";
const WHITE  = "FFFFFF";
const GRAY   = "7F8C8D";
const DARK   = "2C3E50";

const SEV_COLOURS = {
  "Critical": "C0392B",
  "High":     "E67E22",
  "Medium":   "D4AC0D",
  "Low":      "27AE60",
};
const PRIO_COLOURS = {
  "Immediate":  "C0392B",
  "Short-term": "E67E22",
  "Long-term":  "2980B9",
};

// ─── Helpers ──────────────────────────────────────────────────────────────────
function cellBorder() {
  const b = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
  return { top: b, bottom: b, left: b, right: b };
}

function para(text, opts = {}) {
  return new Paragraph({
    children: [new TextRun({ text, ...opts })],
    spacing: { after: opts.after ?? 80 },
    alignment: opts.align ?? AlignmentType.LEFT,
  });
}

function headingPara(text, level = HeadingLevel.HEADING_1) {
  return new Paragraph({ heading: level, children: [new TextRun({ text })] });
}

function bullet(text) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    children: [new TextRun({ text, size: 20, color: DARK })],
  });
}

function hrLine() {
  return new Paragraph({
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: NAVY, space: 1 } },
    children: [],
    spacing: { after: 80 },
  });
}

function tableHeaderCell(text, width) {
  return new TableCell({
    borders: cellBorder(),
    width: { size: width, type: WidthType.DXA },
    shading: { fill: NAVY, type: ShadingType.CLEAR },
    margins: { top: 80, bottom: 80, left: 100, right: 100 },
    children: [new Paragraph({
      children: [new TextRun({ text, bold: true, color: WHITE, size: 18 })],
    })],
  });
}

function tableCell(content, width, bgColor = WHITE) {
  const children = typeof content === 'string'
    ? [new Paragraph({ children: [new TextRun({ text: content, size: 18, color: DARK })], spacing: { after: 0 } })]
    : content;
  return new TableCell({
    borders: cellBorder(),
    width: { size: width, type: WidthType.DXA },
    shading: { fill: bgColor, type: ShadingType.CLEAR },
    margins: { top: 80, bottom: 80, left: 100, right: 100 },
    children,
  });
}

// ─── Sections ─────────────────────────────────────────────────────────────────

function coverSection(ddr) {
  const prop = ddr.property_info || {};
  const rows = [
    ["Property",           prop.name || "Not Available"],
    ["Inspection Date",    prop.inspection_date || "Not Available"],
    ["Report ID",          prop.report_id || "Not Available"],
    ["Inspector",          prop.inspector || "Not Available"],
    ["Thermal Technician", prop.thermal_technician || "Not Available"],
  ];

  const children = [
    new Paragraph({
      children: [new TextRun({ text: "DETAILED DIAGNOSTIC REPORT", bold: true, size: 48, color: NAVY })],
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
    }),
    new Paragraph({
      children: [new TextRun({ text: prop.name || "", size: 26, color: TEAL })],
      alignment: AlignmentType.CENTER,
      spacing: { after: 400 },
    }),
    new Table({
      width: { size: 9360, type: WidthType.DXA },
      columnWidths: [2500, 6860],
      rows: rows.map(([label, val]) => new TableRow({
        children: [
          new TableCell({
            borders: cellBorder(), width: { size: 2500, type: WidthType.DXA },
            shading: { fill: LIGHT, type: ShadingType.CLEAR },
            margins: { top: 80, bottom: 80, left: 120, right: 120 },
            children: [new Paragraph({ children: [new TextRun({ text: label, bold: true, size: 20, color: NAVY })] })],
          }),
          new TableCell({
            borders: cellBorder(), width: { size: 6860, type: WidthType.DXA },
            margins: { top: 80, bottom: 80, left: 120, right: 120 },
            children: [new Paragraph({ children: [new TextRun({ text: val, size: 20 })] })],
          }),
        ],
      })),
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
  return children;
}

function propertySummary(ddr) {
  return [
    hrLine(),
    headingPara("1. Property Issue Summary"),
    para(ddr.property_issue_summary || "Not Available", { size: 20, color: DARK, after: 160 }),
  ];
}

function areaObservations(ddr) {
  const out = [hrLine(), headingPara("2. Area-wise Observations")];
  for (const area of (ddr.area_observations || [])) {
    out.push(new Paragraph({
      heading: HeadingLevel.HEADING_2,
      children: [new TextRun({ text: area.area || "", color: TEAL })],
      spacing: { before: 160, after: 80 },
    }));

    for (const obs of (area.observations || [])) {
      out.push(bullet(obs));
    }

    if (area.thermal_findings) {
      out.push(new Paragraph({
        children: [
          new TextRun({ text: "Thermal Findings: ", bold: true, color: TEAL, size: 19 }),
          new TextRun({ text: area.thermal_findings, size: 19, color: DARK }),
        ],
        shading: { fill: "E8F6F8", type: ShadingType.CLEAR },
        spacing: { before: 80, after: 120 },
      }));
    }

    const refs = area.image_refs || [];
    if (refs.length > 0) {
      out.push(para("Image References: " + refs.join(", "), { italics: true, color: GRAY, size: 18 }));
    }
  }
  return out;
}

function rootCauses(ddr) {
  const causes = ddr.probable_root_causes || [];
  const tableRows = [
    new TableRow({
      children: [
        tableHeaderCell("Issue", 2800),
        tableHeaderCell("Root Cause", 6560),
      ],
    }),
    ...causes.map((c, i) => new TableRow({
      children: [
        tableCell(c.issue || "", 2800, i % 2 === 0 ? WHITE : LIGHT),
        tableCell(c.root_cause || "", 6560, i % 2 === 0 ? WHITE : LIGHT),
      ],
    })),
  ];

  return [
    hrLine(),
    headingPara("3. Probable Root Causes"),
    new Table({
      width: { size: 9360, type: WidthType.DXA },
      columnWidths: [2800, 6560],
      rows: tableRows,
    }),
  ];
}

function severityAssessment(ddr) {
  const items = ddr.severity_assessment || [];
  const tableRows = [
    new TableRow({
      children: [
        tableHeaderCell("Area", 3000),
        tableHeaderCell("Severity", 1200),
        tableHeaderCell("Reasoning", 5160),
      ],
    }),
    ...items.map((item, i) => {
      const sev = item.severity || "Low";
      const col = SEV_COLOURS[sev] || "27AE60";
      return new TableRow({
        children: [
          tableCell(item.area || "", 3000, i % 2 === 0 ? WHITE : LIGHT),
          new TableCell({
            borders: cellBorder(), width: { size: 1200, type: WidthType.DXA },
            shading: { fill: i % 2 === 0 ? WHITE : LIGHT, type: ShadingType.CLEAR },
            margins: { top: 80, bottom: 80, left: 100, right: 100 },
            children: [new Paragraph({ children: [new TextRun({ text: sev, bold: true, color: col, size: 18 })] })],
          }),
          tableCell(item.reasoning || "", 5160, i % 2 === 0 ? WHITE : LIGHT),
        ],
      });
    }),
  ];

  return [
    hrLine(),
    headingPara("4. Severity Assessment"),
    new Table({
      width: { size: 9360, type: WidthType.DXA },
      columnWidths: [3000, 1200, 5160],
      rows: tableRows,
    }),
  ];
}

function recommendedActions(ddr) {
  const actions = ddr.recommended_actions || [];
  const tableRows = [
    new TableRow({
      children: [
        tableHeaderCell("Priority", 1500),
        tableHeaderCell("Area", 2200),
        tableHeaderCell("Action", 5660),
      ],
    }),
    ...actions.map((a, i) => {
      const prio = a.priority || "Long-term";
      const col  = PRIO_COLOURS[prio] || "2980B9";
      return new TableRow({
        children: [
          new TableCell({
            borders: cellBorder(), width: { size: 1500, type: WidthType.DXA },
            shading: { fill: i % 2 === 0 ? WHITE : LIGHT, type: ShadingType.CLEAR },
            margins: { top: 80, bottom: 80, left: 100, right: 100 },
            children: [new Paragraph({ children: [new TextRun({ text: prio, bold: true, color: col, size: 18 })] })],
          }),
          tableCell(a.area || "", 2200, i % 2 === 0 ? WHITE : LIGHT),
          tableCell(a.action || "", 5660, i % 2 === 0 ? WHITE : LIGHT),
        ],
      });
    }),
  ];

  return [
    hrLine(),
    headingPara("5. Recommended Actions"),
    new Table({
      width: { size: 9360, type: WidthType.DXA },
      columnWidths: [1500, 2200, 5660],
      rows: tableRows,
    }),
  ];
}

function additionalNotes(ddr) {
  const notes = ddr.additional_notes || [];
  return [
    hrLine(),
    headingPara("6. Additional Notes"),
    ...(notes.length ? notes.map(n => bullet(n)) : [para("Not Available", { italics: true, color: GRAY })]),
  ];
}

function missingInfo(ddr) {
  const items = ddr.missing_or_unclear || [];
  return [
    hrLine(),
    headingPara("7. Missing or Unclear Information"),
    ...(items.length ? items.map(i => bullet(i)) : [para("No missing information identified.", { color: DARK })]),
  ];
}

// ─── Main ─────────────────────────────────────────────────────────────────────
async function exportDocx(ddrPath, outputPath) {
  const ddr = JSON.parse(fs.readFileSync(ddrPath, 'utf8'));
  const prop = ddr.property_info || {};

  const allChildren = [
    ...coverSection(ddr),
    ...propertySummary(ddr),
    ...areaObservations(ddr),
    ...rootCauses(ddr),
    ...severityAssessment(ddr),
    ...recommendedActions(ddr),
    ...additionalNotes(ddr),
    ...missingInfo(ddr),
  ];

  const doc = new Document({
    numbering: {
      config: [{
        reference: "bullets",
        levels: [{
          level: 0,
          format: LevelFormat.BULLET,
          text: "\u2022",
          alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } },
        }],
      }],
    },
    styles: {
      default: { document: { run: { font: "Arial", size: 20 } } },
      paragraphStyles: [
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { size: 28, bold: true, font: "Arial", color: NAVY },
          paragraph: { spacing: { before: 240, after: 120 }, outlineLevel: 0 } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { size: 22, bold: true, font: "Arial", color: TEAL },
          paragraph: { spacing: { before: 160, after: 80 }, outlineLevel: 1 } },
      ],
    },
    sections: [{
      properties: {
        page: {
          size: { width: 12240, height: 15840 },
          margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
        },
      },
      headers: {
        default: new Header({
          children: [new Paragraph({
            children: [
              new TextRun({ text: "DETAILED DIAGNOSTIC REPORT  |  ", bold: true, color: NAVY, size: 18 }),
              new TextRun({ text: prop.name || "", color: GRAY, size: 18 }),
            ],
            border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: NAVY, space: 1 } },
          })],
        }),
      },
      footers: {
        default: new Footer({
          children: [new Paragraph({
            children: [
              new TextRun({ text: `Report ID: ${prop.report_id || ""}   |   Page `, size: 16, color: GRAY }),
              new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GRAY }),
              new TextRun({ text: "   |   Confidential", size: 16, color: GRAY }),
            ],
            alignment: AlignmentType.CENTER,
          })],
        }),
      },
      children: allChildren,
    }],
  });

  const buffer = await Packer.toBuffer(doc);
  fs.writeFileSync(outputPath, buffer);
  console.log(`DOCX saved: ${outputPath}`);
}

// ─── CLI entry ────────────────────────────────────────────────────────────────
const [,, ddrPath, outputPath] = process.argv;
if (!ddrPath || !outputPath) {
  console.error("Usage: node docx_exporter.js <ddr.json> <output.docx>");
  process.exit(1);
}
exportDocx(ddrPath, outputPath).catch(e => { console.error(e); process.exit(1); });
