const $ = (id) => document.getElementById(id);
let config;
let analysis;
let analyzedRequest;
let exportedReport;

const SAMPLE_REQUEST = "We need an AI engineer to help us build agent workflows.";
const LABELS = {
  outcome: "Business outcome and success measure",
  scope: "Systems, deliverables, and responsibilities",
  seniority: "Seniority and ownership level",
  employment: "Employment type",
  location: "Location and work arrangement",
  skills: "Essential and trainable skills",
  budget: "Budget and compensation evidence",
  timeline: "Start timing and constraints",
};
const CUSTOM_ROLE_KEYS = [
  "title", "industry", "responsibilities", "must_have_skills", "preferred_skills",
  "adjacent_titles", "sourcing_keywords", "assessment", "experience_range",
];

function element(tag, text) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  return item;
}

function titleCase(value) {
  return String(value).replaceAll("_", " ").replace(/^./, (char) => char.toUpperCase());
}

function list(items, className = "report-list") {
  const node = element("ul");
  node.className = className;
  for (const item of items || []) node.append(element("li", String(item)));
  if (!items?.length) node.append(element("li", "Not supplied"));
  return node;
}

function module(title, description, className = "") {
  const section = element("section");
  section.className = `report-module ${className}`.trim();
  section.setAttribute("aria-label", title);
  section.id = "report-section-" + title.split(".")[0];
  const heading = element("div");
  heading.className = "report-module-heading";
  heading.append(element("p", "HIRING PLAN"), element("h3", title));
  section.append(heading);
  if (description) section.append(element("p", description));
  return section;
}

function subheading(parent, title) {
  parent.append(element("h4", title));
}

function textField(parent, label, value, source = "Template recommendation") {
  const card = element("div");
  card.className = "report-fact";
  card.append(element("span", label));
  const content = element("p", value || "Not supplied");
  card.append(content);
  if (source) {
    const badge = element("span", source);
    badge.className = "evidence-badge";
    card.append(badge);
  }
  parent.append(card);
}

function factGrid(parent, entries) {
  const grid = element("div");
  grid.className = "fact-grid";
  for (const [label, value, source] of entries) textField(grid, label, value, source);
  parent.append(grid);
}

function keyValues(parent, entries) {
  const values = element("dl");
  values.className = "key-values";
  for (const [label, value] of entries) {
    values.append(element("dt", label), element("dd", String(value)));
  }
  parent.append(values);
}

function externalLink(url, label) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:") return element("span", "Source URL unavailable");
    const anchor = element("a", label || parsed.hostname);
    anchor.href = parsed.href;
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
    return anchor;
  } catch {
    return element("span", "Source URL unavailable");
  }
}

function copyableSearch(query, label) {
  const wrapper = element("div");
  wrapper.className = "search-card";
  wrapper.append(element("h4", label));
  const code = element("pre", query || "Confirm role terms first.");
  code.tabIndex = 0;
  code.setAttribute("aria-label", `${label} string`);
  wrapper.append(code);
  const button = element("button", "Copy search");
  button.type = "button";
  button.className = "secondary copy-search";
  button.setAttribute("aria-label", `Copy ${label} string`);
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(query);
      $("status").textContent = `${label} copied.`;
    } catch {
      $("status").textContent = "Clipboard unavailable; select and copy the string.";
    }
  });
  wrapper.append(button);
  return wrapper;
}

function scorecardTable(rows) {
  const wrapper = element("div");
  wrapper.className = "table-scroll";
  wrapper.tabIndex = 0;
  wrapper.setAttribute("role", "region");
  wrapper.setAttribute("aria-label", "Interview scorecard dimensions and weights");
  const table = element("table");
  const head = element("thead");
  const headerRow = element("tr");
  for (const label of ["Dimension", "Weight", "Evidence to seek"]) headerRow.append(element("th", label));
  head.append(headerRow);
  const body = element("tbody");
  for (const row of rows || []) {
    const tr = element("tr");
    tr.append(element("th", row.dimension), element("td", `${row.weight_percent}%`), element("td", row.evidence_to_seek));
    body.append(tr);
  }
  table.append(head, body);
  wrapper.append(table);
  return wrapper;
}

function renderReport(plan) {
  const root = $("output");
  root.replaceChildren();
  const summary = element("div");
  summary.className = "report-summary";
  summary.append(element("h3", "Executive summary"), element("p", plan.role.title + " · " + plan.role.business_outcome));
  const actions = [...(plan.health.missing_evidence || []), ...(plan.health.contradictory || []).map((i) => i.message)];
  summary.append(element("strong", "Outstanding actions"), list(actions.length ? actions : ["Confirm recommendations with the hiring manager."]));
  root.append(summary);
  const nav = element("nav");
  nav.className = "report-navigation";
  nav.setAttribute("aria-label", "Report sections");
  for (const [i, name] of ["Requirements", "Role", "Candidate target", "Sourcing", "Selection", "Compensation"].entries()) {
    const link = element("a", name);
    link.href = "#report-section-" + (i + 1);
    nav.append(link);
  }
  root.append(nav);
  const health = plan.health;
  const knownCount = Object.keys(health.confirmed || {}).length;
  const requiredCount = knownCount + (health.unknown || []).length;

  const completeness = module("1. Requirement health", "Evidence status, unresolved requirements, and review signals.", "report-module--wide");
  const completion = element("div");
  completion.className = "completeness-card";
  const percent = requiredCount ? Math.round(knownCount / requiredCount * 100) : 0;
  const progress = element("progress");
  progress.max = 100;
  progress.value = percent;
  progress.setAttribute("aria-label", `Requirement completeness: ${percent}%`);
  completion.append(element("strong", `${percent}% specified`), progress, element("span", `${knownCount} confirmed · ${health.unknown.length} unknown`));
  completeness.append(completion);
  const evidenceGrid = element("div");
  evidenceGrid.className = "fact-grid";
  textField(evidenceGrid, "Confirmed by recruiter", Object.entries(health.confirmed || {}).map(([key, entry]) => `${LABELS[key] || titleCase(key)}: ${entry.value}`).join("\n"), "User-entered; not independently verified");
  textField(evidenceGrid, "Unknown and assumed", (health.unknown || []).map((key) => `${LABELS[key] || titleCase(key)}: ${health.assumptions[key]}`).join("\n") || "No unresolved fields", "Explicitly acknowledged");
  textField(evidenceGrid, "Missing evidence", (health.missing_evidence || []).join("\n") || "No missing evidence listed", "Evidence gap");
  textField(evidenceGrid, "Ambiguity and contradictions", [...(health.ambiguous || []).map((item) => item.message || item.question || item.field), ...(health.contradictory || []).map((item) => item.message)].join("\n") || "None reported", "Review with hiring manager");
  textField(evidenceGrid, "Fairness review", health.fairness_review, "Local heuristic; manual review required");
  textField(evidenceGrid, "Model and recommendation sources", `${health.recommendation_sources?.model_decisions || "No model provenance"}\n${health.recommendation_sources?.template_recommendations || "No template provenance"}`, "Evidence provenance");
  completeness.append(evidenceGrid);
  root.append(completeness);

  const role = plan.role;
  const roleModule = module("2. Role definition", "Outcome-led role scope with evidence labels.", "report-module--wide");
  roleModule.append(element("h4", role.title));
  factGrid(roleModule, [
    ["Seniority", role.seniority, "User-confirmed level"],
    ["Experience range", role.experience_range, role.experience_assumptions || "Separate from seniority"],
    ["Employment", role.employment_type, "User-confirmed or unresolved"],
    ["Location", role.location_assumption, "User-confirmed or unresolved"],
    ["Business outcome", role.business_outcome, "User-confirmed or unresolved"],
    ["Responsibilities and scope", role.scope, "User-confirmed or unresolved"],
  ]);
  subheading(roleModule, "Responsibilities"); roleModule.append(list(role.responsibilities));
  subheading(roleModule, "Essential capabilities"); roleModule.append(list(role.must_have_skills));
  roleModule.append(element("p", role.role_skill_source || "Confirm skill provenance with the hiring manager."));
  subheading(roleModule, "Preferred capabilities"); roleModule.append(list(role.preferred_skills));
  if (role.suggested_skills?.length) {
    subheading(roleModule, "Suggestions to validate"); roleModule.append(list(role.suggested_skills));
  }
  if (role.unclassified_skills?.length) {
    subheading(roleModule, "Skills awaiting priority"); roleModule.append(list(role.unclassified_skills));
  }
  subheading(roleModule, "Success measures"); roleModule.append(list(role.success_measures));
  subheading(roleModule, "Interview stages"); roleModule.append(list(role.interview_stages));
  roleModule.append(element("p", `Recommendation basis: ${role.recommendation_basis || "Role-track template"}.`));
  root.append(roleModule);

  const target = plan.candidate_target;
  const targetModule = module("3. Candidate target", "Separate ideal profile from minimum requirements.");
  const profileSource = plan.role.recommendation_basis === "Custom role fields"
    ? "Manager-entered custom criteria; verify relevance"
    : "Template-derived; confirm fit";
  textField(targetModule, "Ideal profile", target.ideal_profile?.summary, profileSource);
  targetModule.append(list(target.ideal_profile?.capabilities));
  textField(targetModule, "Minimum viable profile", target.minimum_viable_profile?.summary, profileSource);
  targetModule.append(list(target.minimum_viable_profile?.essential_capabilities));
  subheading(targetModule, "Adjacent titles"); targetModule.append(list(target.adjacent_titles));
  subheading(targetModule, "Relevant backgrounds"); targetModule.append(element("p", target.likely_backgrounds || "Confirm with manager"));
  root.append(targetModule);

  const discovery = plan.discovery;
  const discoveryModule = module("4. Sourcing strategy", "Reusable searches; no live candidate or market search.");
  subheading(discoveryModule, "Channels and source pools");
  discoveryModule.append(list([...(discovery.channels || []), ...(discovery.source_company_categories || [])]));
  if (discovery.source_organizations?.length) {
    subheading(discoveryModule, "Illustrative organizations");
    for (const item of discovery.source_organizations) {
      const lead = element("p");
      lead.append(externalLink(item.url, item.name), document.createTextNode(" · " + item.focus));
      discoveryModule.append(lead);
    }
    discoveryModule.append(element("p", discovery.organization_caveat));
  }
  discoveryModule.append(copyableSearch(discovery.boolean_search, "Boolean search"));
  discoveryModule.append(copyableSearch(discovery.broadened_search, "Broadened search"));
  discoveryModule.append(copyableSearch(discovery.linkedin_search, "LinkedIn search"));
  discoveryModule.append(copyableSearch(discovery.job_board_search, "Job-board search"));
  if (discovery.domain_search) discoveryModule.append(copyableSearch(discovery.domain_search, "Domain-focused search"));
  subheading(discoveryModule, "Sourcing steps"); discoveryModule.append(list(discovery.sourcing_steps));
  discoveryModule.append(element("p", discovery.evidence_limit || "No live sourcing evidence supplied."));
  root.append(discoveryModule);

  const selection = plan.selection;
  const selectionModule = module("5. Structured selection", "Job-related evidence with human review.");
  subheading(selectionModule, "Resume evidence filters");
  const filterList = (selection.resume_filters || []).map((item) => `${item.criterion} — ${item.evidence_to_verify}`);
  selectionModule.append(list(filterList));
  textField(selectionModule, "Knockout rule", selection.knockout_criteria, "Must be essential and confirmed");
  for (const check of selection.knockout_checks || []) {
    textField(selectionModule, check.skill, check.evidence, check.decision);
  }
  subheading(selectionModule, "Screening questions");
  for (const item of selection.screening_questions || []) {
    textField(selectionModule, item.question, item.strong_evidence, "Strong evidence");
  }
  subheading(selectionModule, "Interview scorecard"); selectionModule.append(scorecardTable(selection.scorecard));
  textField(selectionModule, "Rating scale", `${selection.rating_scale?.['1'] || ""}\n${selection.rating_scale?.['3'] || ""}\n${selection.rating_scale?.['5'] || ""}\n${selection.rating_scale?.calculation || ""}`, "Document evidence for each rating");
  textField(selectionModule, "Practical assessment", selection.assessment?.task, selection.assessment?.timebox);
  selectionModule.append(list(selection.assessment?.evaluation));
  subheading(selectionModule, "Suggested timeboxes"); selectionModule.append(list(selection.interview_timeboxes));
  subheading(selectionModule, "Red flags to investigate"); selectionModule.append(list(selection.red_flags));
  textField(selectionModule, "Decision boundary", selection.rejection_criteria, "Human decision only");
  root.append(selectionModule);

  const compensation = plan.compensation;
  const compensationModule = module("6. Compensation evidence", "Show sourced context only when relevant.");
  const range = compensation.range
    ? `${compensation.currency} ${compensation.range[0]}–${compensation.range[1]} · ${compensation.period}`
    : "No evidence-based range available";
  textField(compensationModule, compensation.range_kind || "Compensation range", range, compensation.confidence);
  textField(compensationModule, "Recommendation note", compensation.note || compensation.limitations, "Evidence limitations");
  subheading(compensationModule, "Factors to verify");
  keyValues(compensationModule, [
    ["Potential upward factors", (compensation.upward_factors || []).join("; ")],
    ["Potential downward factors", (compensation.downward_factors || []).join("; ")],
  ]);
  if (compensation.evidence) {
    subheading(compensationModule, "Submitted evidence");
    const reviewed = Boolean(compensation.evidence.url && compensation.evidence.source_id);
    if (reviewed) compensationModule.append(externalLink(compensation.evidence.url, "Open reviewed source"));
    compensationModule.append(element("p", reviewed ? "Reviewed publisher metadata" : "Submitted evidence; verify independently"));
    keyValues(compensationModule, Object.entries(compensation.evidence).map(([key, value]) => [titleCase(key), value]));
  }
  for (const item of compensation.published_reference_evidence || []) {
    const evidence = element("article");
    evidence.className = "source-card";
    evidence.append(element("h4", item.source));
    evidence.append(element("p", item.source_date));
    evidence.append(externalLink(item.url, "Open compensation source"));
    factGrid(evidence, [
      ["Geography", item.geography, "Source context"],
      ["Role comparison", item.role, "Not role-specific evidence"],
      ["Seniority", item.seniority, "Not stated"],
      ["Currency and period", item.currency_and_period, "Source units"],
      ["Methodology", item.methodology, "Limitations stated"],
    ]);
    evidence.append(list(item.published_observations));
    evidence.append(element("p", item.limitations));
    compensationModule.append(evidence);
  }
  root.append(compensationModule);

  const limitations = element("p");
  limitations.className = "report-limitations";
  limitations.textContent = `Known limitations: ${(plan.limitations || []).join(" ")}`;
  root.append(limitations);
}

async function post(path, payload) {
  let response;
  try {
    response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error("Local service unavailable. Check the server and retry.");
  }
  let result;
  try {
    result = await response.json();
  } catch {
    throw new Error("Local service returned an unreadable response.");
  }
  if (!response.ok) {
    const error = new Error(result.error || "Request failed. Try again.");
    error.status = response.status;
    throw error;
  }
  return result;
}

function clearAnalysis() {
  analysis = undefined;
  analyzedRequest = undefined;
  exportedReport = undefined;
  $("clarify").hidden = true;
  $("result").hidden = true;
  $("status").textContent = "";
}

function clearDraft() {
  exportedReport = undefined;
  $("result").hidden = true;
}

function clearIssueAcknowledgements() {
  for (const checkbox of document.querySelectorAll(".issue-card input")) checkbox.checked = false;
  clearDraft();
}

function customRoleInput() {
  return Object.fromEntries(CUSTOM_ROLE_KEYS.map((key) => [key, $(`custom-${key.replaceAll("_", "-")}`).value.trim()]));
}

function updateCustomRoleVisibility() {
  const enabled = $("track").value === "custom";
  $("customRoleFields").hidden = !enabled;
  for (const id of ["custom-title", "custom-responsibilities", "custom-must-have-skills"]) {
    $(`${id}`).required = enabled;
    $(`${id}`).setAttribute("aria-required", String(enabled));
  }
}

function renderIssues(items) {
  const previous = new Set(Array.from(document.querySelectorAll(".issue-card input:checked")).map((c) => c.id));
  const issues = $("issueList");
  issues.replaceChildren();
  for (const issue of items) {
    if (issue.id === "prohibited_criteria") continue;
    const card = element("div");
    card.className = "issue-card";
    card.dataset.issueId = issue.id;
    card.append(element("p", issue.message));
    if (issue.question) card.append(element("p", issue.question));
    const label = element("label", "I reviewed this issue; the plan will preserve uncertainty.");
    label.className = "check-label";
    const checkbox = element("input");
    checkbox.type = "checkbox";
    checkbox.checked = previous.has("issue-" + issue.id);
    checkbox.id = `issue-${issue.id}`;
    checkbox.addEventListener("change", clearDraft);
    label.prepend(checkbox);
    card.append(label);
    issues.append(card);
  }

}

function renderReview(review, mode) {
  const summary = $("reviewSummary");
  summary.replaceChildren();
  const lines = [
    `Missing fields: ${review.missing.map((key) => LABELS[key]).join(", ") || "None flagged"}.`,
    `Ambiguous fields: ${review.ambiguous.map((key) => LABELS[key]).join(", ") || "None flagged"}.`,
    `Contradictions: ${review.contradictions.length}.`,
    "Signals are uncalibrated estimates, not confirmed facts.",
  ];
  const list = element("ul");
  for (const line of lines) list.append(element("li", line));
  summary.append(list);

  $("followups").replaceChildren();
  for (const question of review.questions) $("followups").append(element("li", question));

  renderIssues(review.issues);

  const fields = $("fields");
  fields.replaceChildren();
  for (const [key, prompt] of Object.entries(config.fields)) {
    const box = element("div");
    box.className = "field-box";
    const label = element("label", LABELS[key]);
    label.htmlFor = `field-${key}`;
    const probability = review.uncertainty[key].probability;
    const state = review.missing.includes(key) ? "Likely missing" : review.ambiguous.includes(key) ? "Uncertain" : "Likely stated";
    const sourceLabel = mode === "live" ? "model estimate" : "illustrative fixture estimate";
    const signal = element("p", `${state} · ${Math.round(probability * 100)}% ${sourceLabel}`);
    signal.className = "signal";
    const help = element("p", prompt);
    help.className = "hint";
    const textarea = element("textarea");
    textarea.id = `field-${key}`;
    textarea.maxLength = 2000;
    textarea.placeholder = "Enter a manager-confirmed answer";
    textarea.addEventListener("input", clearIssueAcknowledgements);
    const acknowledge = element("label", "Leave unknown; keep it explicit.");
    acknowledge.className = "check-label";
    const check = element("input");
    check.type = "checkbox";
    check.id = `unknown-${key}`;
    check.addEventListener("change", clearDraft);
    acknowledge.prepend(check);
    box.append(label, signal, help, textarea, acknowledge);
    fields.append(box);
  }
}

async function initialize() {
  try {
    config = await (await fetch("/config", { cache: "no-store" })).json();
    $("configStatus").textContent = config.configured
      ? "Server configuration is present. API access remains unverified."
      : "No assessment API configuration is present. Offline example makes no model call.";
    for (const [key, value] of Object.entries(config.tracks)) {
      const option = element("option", value);
      option.value = key;
      $("track").append(option);
    }
    updateCustomRoleVisibility();
    if (!config.configured) $("mode").value = "sample";
  } catch {
    $("configStatus").textContent = "Could not load local configuration.";
  }
}

$("request").addEventListener("input", () => {
  $("request-count").textContent = `${$("request").value.length.toLocaleString()} / 6,000`;
  clearAnalysis();
});
$("mode").addEventListener("change", clearAnalysis);
$("track")?.addEventListener("change", clearDraft);
$("example").addEventListener("click", () => {
  clearAnalysis();
  $("request").value = SAMPLE_REQUEST;
  $("request-count").textContent = `${SAMPLE_REQUEST.length} / 6,000`;
  if (!config?.configured) $("mode").value = "sample";
});

$("analyze").addEventListener("click", async () => {
  clearAnalysis();
  $("analyze").disabled = true;
  $("status").textContent = "Checking missing details and conflicts…";
  try {
    const request = $("request").value;
    const mode = $("mode").value;
    const result = await post("/analyze", { request, mode });
    if (request !== $("request").value || mode !== $("mode").value) throw new Error("Request changed; validate again.");
    analysis = result;
    analyzedRequest = request;
    const identity = result.mode === "live"
      ? `Live · ${result.model}; deployment ${result.deployment}; HTTP ${result.http_status}`
      : "Offline fixture · no model call";
    $("model").textContent = identity;
    renderReview(result.review, result.mode);
    const probabilities = result.decisions;
    const ranked = Object.keys(config.tracks).filter((key) => key !== "custom").sort((a, b) => probabilities[`track_${b}`] - probabilities[`track_${a}`]);
    const top = ranked[0];
    const second = ranked[1];
    $("track").value = probabilities[`track_${top}`] >= 0.8 && probabilities[`track_${top}`] - probabilities[`track_${second}`] >= 0.15 ? top : "custom";
    updateCustomRoleVisibility();
    $("clarify").hidden = false;
    $("status").textContent = "Review every question and unresolved issue.";
    $("clarify").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    $("status").textContent = error.message;
  } finally {
    $("analyze").disabled = false;
  }
});

$("track").addEventListener("change", () => { clearIssueAcknowledgements(); updateCustomRoleVisibility(); });
for (const id of ["low", "high", "currency", "period", "sourceType", "sourceDate", "geography", "roleLevel", "source", "evidenceRole", "evidenceEmployment", "evidenceBasis", "sourceId", "targetCurrency", "targetPeriod", "targetBasis"]) $(id).addEventListener("input", clearDraft);
for (const id of ["sourceType", "sourceDate"]) $(id).addEventListener("change", clearDraft);
for (const key of CUSTOM_ROLE_KEYS) $(`custom-${key.replaceAll("_", "-")}`).addEventListener("input", clearIssueAcknowledgements);

$("generate").addEventListener("click", async () => {
  if (!analysis) return;
  const activeAnalysis = analysis;
  $("generate").disabled = true;
  $("result").hidden = true;
  $("status").textContent = "Checking acknowledgements and building draft…";
  try {
    const answers = Object.fromEntries(Object.keys(config.fields).map((key) => [key, $(`field-${key}`).value]));
    const acknowledgedUnknowns = Object.keys(answers).filter((key) => !answers[key].trim() && $(`unknown-${key}`).checked);
    const missingAcknowledgements = Object.keys(answers).filter((key) => !answers[key].trim() && !$(`unknown-${key}`).checked);
    if (missingAcknowledgements.length) throw new Error("Answer each blank field or mark it unknown.");
    const selectedTrack = $("track").value;
    const customRole = selectedTrack === "custom" ? customRoleInput() : null;
    if (selectedTrack === "custom" && ["title", "responsibilities", "must_have_skills"].some((key) => !customRole[key])) {
      throw new Error("Define the custom role title, responsibilities, and essential skills.");
    }
    let budget = null;
    const compensationIds = ["low", "high", "currency", "period", "sourceType", "sourceDate", "geography", "roleLevel", "source", "evidenceRole", "evidenceEmployment", "evidenceBasis", "sourceId"];
    if (compensationIds.some((id) => $(id).value.trim())) {
      budget = {
        low: Number($("low").value), high: Number($("high").value), currency: $("currency").value,
        period: $("period").value, source_type: $("sourceType").value, source_date: $("sourceDate").value,
        geography: $("geography").value, role_level: $("roleLevel").value, source: $("source").value,
        role_title: $("evidenceRole").value, employment_type: $("evidenceEmployment").value,
        basis: $("evidenceBasis").value, source_id: $("sourceId").value,
      };
    }
    const target = { currency: $("targetCurrency").value, period: $("targetPeriod").value, basis: $("targetBasis").value };
    const payload = { analysis_id: activeAnalysis.analysis_id, request: analyzedRequest, answers,
      track: selectedTrack, custom_role: customRole };
    const reviewed = await post("/review", payload);
    const existing = new Set(Array.from(document.querySelectorAll(".issue-card")).map((c) => c.dataset.issueId));
    const next = new Set(reviewed.issues.filter((i) => i.id !== "prohibited_criteria").map((i) => i.id));
    if (existing.size !== next.size || [...next].some((id) => !existing.has(id))) renderIssues(reviewed.issues);
    const acknowledgedIssues = Array.from(document.querySelectorAll(".issue-card input:checked")).map((c) => c.id.replace("issue-", ""));
    if ([...next].some((id) => !acknowledgedIssues.includes(id))) {
      $("issueList").scrollIntoView({ block: "center" });
      throw new Error("Review the listed ambiguities and contradictions before generating.");
    }
    const exported = await post("/report", { ...payload, budget, compensation_target: target,
      acknowledged_unknowns: acknowledgedUnknowns, acknowledged_issues: acknowledgedIssues });
    const plan = exported.report;
    if (analysis !== activeAnalysis) throw new Error("Request changed; validate again.");
    exportedReport = exported;
    $("reportMeta").textContent = plan.status + " · " + (exported.provenance.mode === "live" ? exported.provenance.model : "Offline fixture; no model called");
    renderReport(plan);
    $("result").hidden = false;
    $("status").textContent = "Draft ready. Human review remains required.";
    $("result-title").tabIndex = -1;
    $("result-title").focus({ preventScroll: true });
    $("result").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    if (error.status === 400 && /analysis|validated/i.test(error.message)) clearAnalysis();
    $("status").textContent = error.message;
  } finally {
    $("generate").disabled = false;
  }
});

$("download").addEventListener("click", () => {
  if (!exportedReport) return;
  const blob = new Blob([JSON.stringify(exportedReport, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = element("a");
  link.href = url;
  link.download = "hirebrief-report.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$("print").addEventListener("click", () => window.print());
initialize();

