const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, LevelFormat, HeadingLevel, BorderStyle,
  WidthType, ShadingType, PageNumber, PageBreak, TableOfContents,
} = require("docx");
const fs = require("fs");

const border = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
const cellBorders = { top: border, bottom: border, left: border, right: border };
const cellMargins = { top: 60, bottom: 60, left: 100, right: 100 };

// Risk colors for table shading (light fills, dark text)
const RISK_FILL = { High: "FBE2E0", Medium: "FCEFD9", Low: "E8EEE2" };
const RISK_TEXT = { High: "9C2B26", Medium: "8A5A11", Low: "3F6B2E" };

function p(text, opts = {}) {
  return new Paragraph({
    children: [new TextRun({ text, ...opts.run })],
    spacing: { after: 160, ...opts.spacing },
    ...opts.paragraph,
  });
}

function heading1(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
}
function heading2(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
}
function heading3(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(text)] });
}

function bullet(text) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    children: [new TextRun(text)],
    spacing: { after: 100 },
  });
}

function cell(text, opts = {}) {
  return new TableCell({
    borders: cellBorders,
    width: { size: opts.width || 1000, type: WidthType.DXA },
    margins: cellMargins,
    shading: opts.fill ? { fill: opts.fill, type: ShadingType.CLEAR } : undefined,
    verticalAlign: "center",
    children: [new Paragraph({
      children: [new TextRun({ text, bold: !!opts.bold, color: opts.color, size: opts.size || 18 })],
    })],
  });
}

// ---------- Load data ----------
const REPORTS_DIR = __dirname + "/../reports";
function loadCSV(path) {
  const raw = fs.readFileSync(path, "utf8").trim().split("\n");
  const headers = raw[0].split(",");
  return raw.slice(1).map(line => {
    // simple CSV split good enough for our generated data (no embedded commas in quoted fields except detail/justification)
    const vals = [];
    let cur = "", inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const c = line[i];
      if (c === '"') { inQuotes = !inQuotes; continue; }
      if (c === ',' && !inQuotes) { vals.push(cur); cur = ""; continue; }
      cur += c;
    }
    vals.push(cur);
    const obj = {};
    headers.forEach((h, i) => obj[h] = (vals[i] || "").replace(/\r$/, ""));
    return obj;
  });
}

const users = loadCSV(REPORTS_DIR + "/users.csv");
const entitlements = loadCSV(REPORTS_DIR + "/entitlements.csv");
const findings = loadCSV(REPORTS_DIR + "/findings.csv");
const cert = loadCSV(REPORTS_DIR + "/certification_log.csv");
const certByFinding = {};
cert.forEach(c => certByFinding[c.finding_id] = c);

const activeUsers = users.filter(u => u.employment_status === "Active").length;
const terminatedUsers = users.filter(u => u.employment_status === "Terminated").length;
const privEnts = entitlements.filter(e => e.is_privileged === "Yes").length;
const byRisk = { High: 0, Medium: 0, Low: 0 };
findings.forEach(f => byRisk[f.risk_rating]++);
const byType = {};
findings.forEach(f => byType[f.finding_type] = (byType[f.finding_type] || 0) + 1);
const byDecision = {};
cert.forEach(c => byDecision[c.decision] = (byDecision[c.decision] || 0) + 1);

// ---------- Build content ----------
const content = [];

// --- Title page ---
content.push(
  new Paragraph({ spacing: { before: 1600 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Meridian General Hospital", bold: true, size: 56 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 600 },
    children: [new TextRun({ text: "Quarterly Identity & Access Review", size: 32, color: "444441" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 },
    children: [new TextRun({ text: "Q1 2026 Access Certification Report", size: 24, bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1200 },
    children: [new TextRun({ text: "Review Period: January 1, 2026 \u2013 March 31, 2026", size: 20, color: "5F5E5A" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: "Prepared by: IT Security & Identity Access Management Team", size: 18, color: "5F5E5A" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: "Report Date: April 8, 2026", size: 18, color: "5F5E5A" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: "Classification: Internal \u2014 Restricted", size: 18, color: "5F5E5A" })] }),
  new Paragraph({ children: [new PageBreak()] }),
);

// --- TOC ---
function tocEntry(text, pageNum, indent = 0) {
  return new Paragraph({
    spacing: { after: 140 },
    indent: { left: indent },
    tabStops: [{ type: "right", position: 9360, leader: "dot" }],
    children: [
      new TextRun(text + "\t" + pageNum),
    ],
  });
}

content.push(
  heading1("Table of Contents"),
  tocEntry("1. Executive Summary", 3),
  tocEntry("1.1 Key Outcomes", 3, 360),
  tocEntry("1.2 Risk Summary", 3, 360),
  tocEntry("2. Scope and Methodology", 4),
  tocEntry("2.1 Scope", 4, 360),
  tocEntry("2.2 Methodology", 4, 360),
  tocEntry("3. Detailed Findings", 6),
  tocEntry("3.1 Segregation of Duties Conflicts", 6, 360),
  tocEntry("3.2 Orphaned Accounts", 6, 360),
  tocEntry("3.3 Excessive Privilege", 6, 360),
  tocEntry("3.4 Privileged Access with Weak Justification", 7, 360),
  tocEntry("3.5 Dormant Access", 7, 360),
  tocEntry("4. Certification Summary", 8),
  tocEntry("4.1 Sign-off", 8, 360),
  tocEntry("5. Recommendations", 9),
  tocEntry("5.1 Next Review", 9, 360),
  new Paragraph({ children: [new PageBreak()] }),
);

// --- 1. Executive Summary ---
content.push(
  heading1("1. Executive Summary"),
  p(
    "This is the Q1 2026 quarterly access review for Meridian General Hospital. It covers identity and " +
    "entitlement data across three core systems \u2014 Entra ID, Epic EHR, and the Finance ERP \u2014 and was run to " +
    "meet our recurring obligations under SOX, HIPAA, and ISO 27001. The goal is simple to state and harder " +
    "to actually do: find access that people no longer need, and prove someone looked at it."
  ),
  p(
    `We reviewed ${users.length} identities and ${entitlements.length} entitlements this cycle. ${findings.length} of those entitlements ` +
    `or account states got flagged for follow-up \u2014 about ${Math.round((findings.length/entitlements.length)*100)}% of everything we looked at. ` +
    `${byRisk.High} findings came back High risk and went straight to IT Security; everything else was resolved by the relevant department manager.`
  ),
  heading2("1.1 Key Outcomes"),
  bullet(`${byDecision["Revoke"] || 0} entitlements were revoked outright, including every orphaned account tied to a former employee.`),
  bullet(`${byDecision["Escalate"] || 0} segregation-of-duties conflicts were escalated to IT Security \u2014 these can't be cleared at the department level.`),
  bullet(`${(byDecision["Approve"] || 0) + (byDecision["Approve (Monitor)"] || 0)} findings were reviewed and signed off by department managers, either with a documented reason or flagged to watch next quarter.`),
  bullet(`Every single finding has a name and a decision attached to it. Nothing was closed without someone accountable for the call.`),
  heading2("1.2 Risk Summary"),
);

function riskSummaryTable() {
  const rows = [
    new TableRow({ children: [
      cell("Risk rating", { width: 2500, bold: true }),
      cell("Findings", { width: 2200, bold: true }),
      cell("Description", { width: 4660, bold: true }),
    ]}),
    new TableRow({ children: [
      cell("High", { width: 2500, fill: RISK_FILL.High, color: RISK_TEXT.High, bold: true }),
      cell(String(byRisk.High), { width: 2200 }),
      cell("Segregation-of-duties conflicts, orphaned privileged access, and active exposure requiring escalation.", { width: 4660 }),
    ]}),
    new TableRow({ children: [
      cell("Medium", { width: 2500, fill: RISK_FILL.Medium, color: RISK_TEXT.Medium, bold: true }),
      cell(String(byRisk.Medium), { width: 2200 }),
      cell("Excessive privilege and undocumented privileged access requiring manager review.", { width: 4660 }),
    ]}),
    new TableRow({ children: [
      cell("Low", { width: 2500, fill: RISK_FILL.Low, color: RISK_TEXT.Low, bold: true }),
      cell(String(byRisk.Low), { width: 2200 }),
      cell("Dormant, unused entitlements on active accounts. Hygiene risk, not active exposure.", { width: 4660 }),
    ]}),
  ];
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [2500, 2200, 4660], rows });
}
content.push(riskSummaryTable());
content.push(new Paragraph({ children: [new PageBreak()] }));

// --- 2. Scope and Methodology ---
content.push(
  heading1("2. Scope and Methodology"),
  heading2("2.1 Scope"),
  p(
    `This review covered every identity in Meridian General Hospital's identity store as of April 1, 2026 \u2014 ` +
    `our review cut-off date. That's ${activeUsers} active employees, plus ${terminatedUsers} recently terminated employees whose ` +
    `offboarding still needed verifying. We looked across three systems:`
  ),
  bullet("Entra ID \u2014 our identity provider and core directory access (this builds directly on the RBAC model from last quarter's role design work)"),
  bullet("Epic EHR \u2014 the clinical and patient records system"),
  bullet("Finance ERP \u2014 accounts payable and the general ledger"),
  p(`${privEnts} entitlements are classified as privileged \u2014 admin rights or sensitive-data access \u2014 and those get extra scrutiny every cycle, whether or not anyone's actually using them.`),
  heading2("2.2 Methodology"),
  p(
    "We ran this in four stages, which is fairly standard for an access certification: collect the data, " +
    "run it through automated risk detection, send findings to managers for a real decision, then write it all up."
  ),
  heading3("Stage 1 \u2014 Data collection"),
  p("We pulled identity records (employment status, manager, login activity) and entitlement records (system, role, grant date, last use, business justification) into one structured dataset."),
  heading3("Stage 2 \u2014 Automated risk detection"),
  p("From there, a rules-based engine checked for five categories of risk, each one tied to a specific compliance control rather than a vague \u201cthis looks off\u201d judgment call. Here's the logic behind each:"),
);

function methodologyTable() {
  const rows = [
    new TableRow({ children: [
      cell("Finding category", { width: 2400, bold: true }),
      cell("Detection logic", { width: 4360, bold: true }),
      cell("Primary control mapping", { width: 2600, bold: true }),
    ]}),
    new TableRow({ children: [
      cell("Orphaned account", { width: 2400 }),
      cell("Entitlement exists for a user whose employment status is Terminated.", { width: 4360 }),
      cell("ISO 27001 A.9.2.6; SOX ITGC", { width: 2600 }),
    ]}),
    new TableRow({ children: [
      cell("Excessive privilege", { width: 2400 }),
      cell("Active user holds an entitlement in a system outside their department\u2019s expected access scope.", { width: 4360 }),
      cell("ISO 27001 A.9.2.5; least privilege", { width: 2600 }),
    ]}),
    new TableRow({ children: [
      cell("Dormant access", { width: 2400 }),
      cell("Entitlement on an active account unused for 90 or more days as of the review date.", { width: 4360 }),
      cell("ISO 27001 A.9.2.5; HIPAA \u00a7164.308(a)(4)", { width: 2600 }),
    ]}),
    new TableRow({ children: [
      cell("Segregation of duties (SoD) conflict", { width: 2400 }),
      cell("Same user holds both halves of a defined conflicting-role pair (e.g. invoice creation and invoice approval).", { width: 4360 }),
      cell("SOX Section 404; ISO 27001 A.6.1.2", { width: 2600 }),
    ]}),
    new TableRow({ children: [
      cell("Privileged access, weak justification", { width: 2400 }),
      cell("Privileged entitlement with a blank, \u201cN/A\u201d, or non-specific business justification on file.", { width: 4360 }),
      cell("ISO 27001 A.9.2.3; SOX ITGC", { width: 2600 }),
    ]}),
  ];
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [2400, 4360, 2600], rows });
}
content.push(methodologyTable());

content.push(
  heading3("Stage 3 \u2014 Manager certification"),
  p(
    "Every finding went to the relevant department manager. They could approve the access (with a documented " +
    "reason), revoke it, or escalate it to IT Security if it was above their pay grade to decide alone. " +
    "Segregation-of-duties conflicts and anything independently rated High risk get escalated automatically, by " +
    "policy \u2014 a manager doesn't get to wave those through on their own judgment. That's the point: the riskiest " +
    "findings always get a second, security-specific look."
  ),
  heading3("Stage 4 \u2014 Reporting"),
  p("Everything gets pulled together into this report, which doubles as the audit trail for Q1 2026 and the starting point for next quarter's review."),
  new Paragraph({ children: [new PageBreak()] }),
);

// --- 3. Detailed Findings ---
content.push(heading1("3. Detailed Findings"));

const sectionsByType = [
  ["Segregation of Duties Conflict", "3.1 Segregation of Duties Conflicts",
    "This is our most serious finding category, and there's only two of them, which is exactly the point \u2014 it shouldn't take many. Two Finance employees hold both the AP Clerk and AP Approver roles in the Finance ERP, which means either one of them could create an invoice and approve it themselves, with no one else ever looking at it. Both went straight to IT Security and the Finance Director for remediation."],
  ["Orphaned Account", "3.2 Orphaned Accounts",
    "Six entitlements were still live for three employees who'd already left \u2014 anywhere from 90 to 165 days after their last day. All six got revoked this cycle. That gap between termination and revocation is the real story here, and it points to a process problem in offboarding that's worth fixing on its own, separate from this review (see Section 5)."],
  ["Excessive Privilege", "3.3 Excessive Privilege",
    "Five active employees had access in systems that had nothing to do with their department \u2014 most often, non-Finance staff with Finance ERP access. When we asked their managers, most confirmed there was no current business reason for it."],
  ["Privileged Access - Weak Justification", "3.4 Privileged Access with Weak Justification",
    "Four privileged entitlements \u2014 including two Entra ID Global Admin grants \u2014 had no real justification on file. Worth being clear about what this finding actually means: it's not necessarily that the access is wrong, it's that nobody can currently prove it was ever a deliberate decision."],
  ["Dormant Access", "3.5 Dormant Access",
    "Fifteen entitlements on active accounts hadn't been touched in 90+ days. None of them were privileged. This one's less \"active risk\" and more accumulated clutter \u2014 access nobody's using but nobody's removed either \u2014 which is why every item here came back Low risk."],
];

function findingsTable(rows) {
  const tableRows = [
    new TableRow({ children: [
      cell("ID", { width: 600, bold: true }),
      cell("Employee", { width: 1700, bold: true }),
      cell("Dept.", { width: 1300, bold: true }),
      cell("System / role", { width: 2200, bold: true }),
      cell("Risk", { width: 800, bold: true }),
      cell("Decision", { width: 1760, bold: true }),
    ]}),
  ];
  rows.forEach(f => {
    const c = certByFinding[f.finding_id] || {};
    tableRows.push(new TableRow({ children: [
      cell(f.finding_id, { width: 600, size: 16 }),
      cell(f.full_name, { width: 1700, size: 16 }),
      cell(f.department, { width: 1300, size: 16 }),
      cell(`${f.system} / ${f.role_assigned}`, { width: 2200, size: 16 }),
      cell(f.risk_rating, { width: 800, size: 16, fill: RISK_FILL[f.risk_rating], color: RISK_TEXT[f.risk_rating], bold: true }),
      cell(c.decision || "", { width: 1760, size: 16 }),
    ]}));
  });
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [600, 1700, 1300, 2200, 800, 1760], rows: tableRows });
}

sectionsByType.forEach(([type, title, intro]) => {
  const rows = findings.filter(f => f.finding_type === type);
  content.push(heading2(title));
  content.push(p(intro));
  content.push(findingsTable(rows));
  content.push(p("", { spacing: { after: 200 } }));
});

content.push(new Paragraph({ children: [new PageBreak()] }));

// --- 4. Certification & sign-off ---
content.push(
  heading1("4. Certification Summary"),
  p(
    "Every finding above got handed to a named reviewer and closed out with one of three calls: Revoke, " +
    "Approve (sometimes with a note to keep watching it), or Escalate. Nothing in this report sat without a " +
    "decision attached to it. Here's how those decisions broke down:"
  ),
);

function decisionTable() {
  const rows = [
    new TableRow({ children: [cell("Decision", { width: 4680, bold: true }), cell("Count", { width: 4680, bold: true })] }),
  ];
  Object.entries(byDecision).forEach(([k, v]) => {
    rows.push(new TableRow({ children: [cell(k, { width: 4680 }), cell(String(v), { width: 4680 })] }));
  });
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [4680, 4680], rows });
}
content.push(decisionTable());

content.push(
  heading2("4.1 Sign-off"),
  p("This report and everything in it has been reviewed and certified by:"),
  new Paragraph({ spacing: { before: 400, after: 80 }, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "888780", space: 1 } },
    children: [new TextRun("                                                              ")] }),
  p("IT Security & IAM Lead \u2014 Name, Title, Date", { run: { color: "5F5E5A", size: 18 } }),
  new Paragraph({ spacing: { before: 400, after: 80 }, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "888780", space: 1 } },
    children: [new TextRun("                                                              ")] }),
  p("Chief Information Security Officer \u2014 Name, Title, Date", { run: { color: "5F5E5A", size: 18 } }),
  new Paragraph({ children: [new PageBreak()] }),
);

// --- 5. Recommendations ---
content.push(
  heading1("5. Recommendations"),
  p("Closing out this cycle's findings is the easy part. Stopping them from coming back is the harder part, and that means fixing a few things upstream:"),
  bullet("Automate offboarding so access gets pulled from Entra ID, Epic EHR, and the Finance ERP the moment someone's terminated \u2014 not whenever IT gets around to it across three different systems."),
  bullet("Put a real system-level block on holding both AP Clerk and AP Approver in the Finance ERP at the same time, instead of catching it after the fact every quarter."),
  bullet("Require a business justification at the moment privileged access is granted \u2014 not three months later when an auditor asks for one."),
  bullet("Set up a 90-day dormancy alert so unused access gets flagged as it happens, rather than piling up until the next quarterly review catches it."),
  heading2("5.1 Next Review"),
  p("The next quarterly access certification for Meridian General Hospital is scheduled for July 2026, covering Q2."),
);

// ---------- Document ----------
const doc = new Document({
  styles: {
    default: { document: { run: { font: "Arial", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 30, bold: true, font: "Arial", color: "0C447C" },
        paragraph: { spacing: { before: 360, after: 220 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 25, bold: true, font: "Arial", color: "222222" },
        paragraph: { spacing: { before: 260, after: 160 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 22, bold: true, font: "Arial", color: "444441" },
        paragraph: { spacing: { before: 200, after: 120 }, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
      },
      titlePage: true,
    },
    headers: {
      default: new Header({ children: [new Paragraph({
        children: [new TextRun({ text: "Meridian General Hospital \u2014 Q1 2026 Access Review", size: 16, color: "888780" })],
        border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "D3D1C7", space: 4 } },
      })] }),
      first: new Header({ children: [new Paragraph({ children: [] })] }),
    },
    footers: {
      default: new Footer({ children: [new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [
          new TextRun({ text: "Page ", size: 16, color: "888780" }),
          new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "888780" }),
          new TextRun({ text: " of ", size: 16, color: "888780" }),
          new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: "888780" }),
        ],
      })] }),
      first: new Footer({ children: [new Paragraph({ children: [] })] }),
    },
    children: content,
  }],
});

Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync(__dirname + "/Q1_2026_Access_Review_Report.docx", buffer);
  console.log("Report written.");
});
