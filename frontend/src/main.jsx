import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowRight,
  BookOpen,
  Check,
  ChevronDown,
  CircleAlert,
  FileText,
  GitBranch,
  History as HistoryIcon,
  LayoutDashboard,
  Library,
  ListChecks,
  Menu,
  Network,
  Search,
  Scale,
  ShieldCheck,
  Sparkles,
  X,
  Zap,
} from "lucide-react";
import "./styles.css";

const nav = [
  { Icon: Sparkles, label: "Ask LIT", view: "ask" },
  { Icon: HistoryIcon, label: "History", view: "history" },
  { Icon: ListChecks, label: "Benchmarks", view: "benchmarks" },
  { Icon: Network, label: "Knowledge graph", view: "graph" },
];

const evidence = [
  {
    id: "ng-bill-undated-constitution-of-the-federal-republic-of-nigeria-sixth-2773c12402:p6",
    title: "Constitution (Sixth Alteration) Bill",
    meta: "Proposed Bill · PDF page 6",
    quote:
      "There shall be established for each State of the Federation a State Police Service…",
    tone: "amber",
  },
  {
    id: "ng-constitution-1999-1999-constitution-of-nigeria-5820:p98",
    title: "1999 Constitution of Nigeria",
    meta: "Constitution · PDF page 98",
    quote:
      "There shall be a police force for Nigeria, which shall be known as the Nigeria Police Force…",
    tone: "green",
  },
  {
    id: "ng-act-2020-police-act:p14",
    title: "Police Act 2020",
    meta: "Referenced source absent from corpus",
    quote:
      "Coverage warning: consequential analysis cannot be completed from the present corpus.",
    tone: "red",
  },
];

function Logo() {
  return (
    <div className="logo">
      <div className="logo-mark">
        <span />
      </div>
      <div>
        <strong>
          LIT <i>NG</i>
        </strong>
        <small>LEGISLATIVE INTELLIGENCE TRACE</small>
      </div>
    </div>
  );
}

function Sidebar({ open, close, onSelect, activeView }) {
  return (
    <aside className={open ? "sidebar open" : "sidebar"}>
      <div className="side-head">
        <Logo />
        <button className="icon mobile" onClick={close}>
          <X size={18} />
        </button>
      </div>
      <nav>
        {nav.map(({ Icon, label, view }) => (
          <button
            onClick={() => {
              onSelect(view);
              close();
            }}
            className={activeView === view ? "active" : ""}
            key={view}
          >
            <Icon size={18} />
            <span>{label}</span>
            {view === "ask" && <span className="live-dot" />}
          </button>
        ))}
      </nav>
      <div className="workspace">
        <span>WORKSPACE</span>
        <button>
          <div className="flag">NG</div>
          <div>
            <b>Nigerian federal law</b>
            <small>Corpus v1 · Local</small>
          </div>
          <ChevronDown size={15} />
        </button>
      </div>
      <div className="corpus-health">
        <div>
          <span>Corpus health</span>
          <b>94%</b>
        </div>
        <div className="health-bar">
          <i />
        </div>
        <p>
          <CircleAlert size={13} /> 339 pages need OCR review
        </p>
      </div>
      <div className="side-foot">
        <div className="avatar">OA</div>
        <div>
          <b>Competition workspace</b>
          <small>Full-context mode</small>
        </div>
        <button className="icon">
          <ChevronDown size={15} />
        </button>
      </div>
    </aside>
  );
}

function GraphView() {
  const [graph, setGraph] = useState(null);
  const [error, setError] = useState("");
  const [relation, setRelation] = useState("all");
  const [selected, setSelected] = useState(null);
  const [query, setQuery] = useState("");
  const [zoom, setZoom] = useState(1);
  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/graph")
      .then((r) =>
        r.json().then((x) => {
          if (!r.ok) throw new Error(x.detail);
          return x;
        }),
      )
      .then(setGraph)
      .catch((e) => setError(e.message));
  }, []);
  if (error)
    return (
      <div className="graph-page">
        <div className="api-error">{error}</div>
      </div>
    );
  if (!graph)
    return (
      <div className="graph-page">
        <p>Building graph view…</p>
      </div>
    );
  const labels = Object.fromEntries(graph.nodes.map((n) => [n.id, n]));
  const colours = {
    amends: "#e0a72d",
    repeals: "#c45c50",
    replaces: "#8d63c7",
    implements: "#2f8fb0",
    operates_under: "#338464",
    references: "#8a9890",
  };
  const positions = Object.fromEntries(
    graph.nodes.map((node, i) => {
      const angle = i * 2.39996;
      const radius = 42 + Math.sqrt(i) * 38;
      return [
        node.id,
        {
          x: 600 + Math.cos(angle) * radius,
          y: 390 + Math.sin(angle) * radius,
        },
      ];
    }),
  );
  const visibleEdges = graph.edges.filter(
    (edge) => relation === "all" || edge.type === relation,
  );
  const matching = new Set(
    graph.nodes
      .filter(
        (node) =>
          !query || node.label.toLowerCase().includes(query.toLowerCase()),
      )
      .map((node) => node.id),
  );
  const degree = {};
  graph.edges.forEach((edge) => {
    degree[edge.source] = (degree[edge.source] || 0) + 1;
    degree[edge.target] = (degree[edge.target] || 0) + 1;
  });
  const chosenEdge = selected?.kind === "edge" ? selected.value : null;
  const chosenNode = selected?.kind === "node" ? selected.value : null;
  const nodeRelationships = chosenNode
    ? graph.edges.filter(
        (edge) =>
          edge.source === chosenNode.id || edge.target === chosenNode.id,
      )
    : [];
  const viewW = 1200 / zoom,
    viewH = 780 / zoom;
  return (
    <div className="graph-page">
      <div className="eyebrow">
        <span />
        <b>LAW-TO-LAW RELATIONSHIPS · CORPUS DERIVED</b>
      </div>
      <h1>Legislative knowledge graph</h1>
      <p>
        An interactive network of Acts, Bills and constitutional instruments.
        Arrows show the direction of amendments, repeals, implementation
        dependencies and explicit statutory references.
      </p>
      <div className="graph-stats">
        <div>
          <b>{graph.stats.documents}</b>
          <span>laws</span>
        </div>
        <div>
          <b>{graph.stats.connected_laws}</b>
          <span>connected laws</span>
        </div>
        <div>
          <b>{graph.stats.edges.toLocaleString()}</b>
          <span>directed links</span>
        </div>
      </div>
      <div className="law-graph-toolbar">
        <label>
          <Search size={15} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Find a law"
          />
        </label>
        <div className="relation-filters">
          <button
            className={relation === "all" ? "active" : ""}
            onClick={() => setRelation("all")}
          >
            All
          </button>
          {Object.entries(graph.stats.relationship_counts || {}).map(
            ([type, count]) => (
              <button
                className={relation === type ? "active" : ""}
                onClick={() => setRelation(type)}
                key={type}
              >
                <i style={{ background: colours[type] }} />
                {type.replace("_", " ")} <small>{count}</small>
              </button>
            ),
          )}
        </div>
        <div className="zoom-controls">
          <button onClick={() => setZoom(Math.max(0.65, zoom - 0.15))}>
            −
          </button>
          <span>{Math.round(zoom * 100)}%</span>
          <button onClick={() => setZoom(Math.min(2, zoom + 0.15))}>+</button>
        </div>
      </div>
      <div className="law-graph-layout">
        <section className="law-graph-canvas">
          <svg
            viewBox={`${600 - viewW / 2} ${390 - viewH / 2} ${viewW} ${viewH}`}
            role="img"
            aria-label="Network graph linking Nigerian legislation"
          >
            <defs>
              {Object.entries(colours).map(([type, color]) => (
                <marker
                  key={type}
                  id={`arrow-${type}`}
                  markerWidth="8"
                  markerHeight="8"
                  refX="7"
                  refY="3"
                  orient="auto"
                >
                  <path d="M0,0 L0,6 L8,3 z" fill={color} />
                </marker>
              ))}
            </defs>
            <g className="law-edges">
              {visibleEdges.map((edge, i) => {
                const a = positions[edge.source],
                  b = positions[edge.target];
                if (!a || !b) return null;
                const active = chosenEdge === edge;
                return (
                  <line
                    key={i}
                    x1={a.x}
                    y1={a.y}
                    x2={b.x}
                    y2={b.y}
                    stroke={colours[edge.type] || colours.references}
                    strokeWidth={
                      active
                        ? 3
                        : edge.confidence === "explicit_title_reference"
                          ? 1.2
                          : 0.8
                    }
                    strokeDasharray={
                      edge.confidence === "title_derived_requires_review"
                        ? "5 4"
                        : undefined
                    }
                    opacity={active ? 1 : 0.42}
                    markerEnd={`url(#arrow-${edge.type})`}
                    onClick={() => setSelected({ kind: "edge", value: edge })}
                  />
                );
              })}
            </g>
            <g className="law-nodes">
              {graph.nodes.map((node) => {
                const p = positions[node.id],
                  isBill = node.category?.toLowerCase().includes("bill"),
                  isMatch = matching.has(node.id),
                  active = chosenNode?.id === node.id,
                  r = 4 + Math.min(7, (degree[node.id] || 0) * 0.7);
                return (
                  <g
                    key={node.id}
                    transform={`translate(${p.x} ${p.y})`}
                    opacity={query && !isMatch ? 0.18 : 1}
                    onClick={() => setSelected({ kind: "node", value: node })}
                    className="law-node-svg"
                  >
                    {isBill ? (
                      <polygon
                        points={`0,-${r + 2} ${r + 2},0 0,${r + 2} -${r + 2},0`}
                        fill={active ? "#39d98a" : "#e2ad3e"}
                        stroke="#fff"
                        strokeWidth="1.5"
                      />
                    ) : (
                      <circle
                        r={r}
                        fill={
                          active
                            ? "#39d98a"
                            : node.category === "Constitution"
                              ? "#8d63c7"
                              : "#0b6b47"
                        }
                        stroke="#fff"
                        strokeWidth="1.5"
                      />
                    )}
                    <text
                      className={active || (isMatch && query) ? "visible" : ""}
                      x={r + 5}
                      y="3"
                    >
                      {node.label}
                    </text>
                  </g>
                );
              })}
            </g>
          </svg>
          <div className="graph-legend">
            <span>
              <i className="act" />
              Act/law
            </span>
            <span>
              <i className="bill" />
              Bill
            </span>
            <span>
              <i className="constitution" />
              Constitution
            </span>
            <span>
              <b>— —</b> review required
            </span>
          </div>
        </section>
        <aside className="graph-inspector">
          {chosenEdge ? (
            <>
              <span className="insight-label">SELECTED LINK</span>
              <h3>{labels[chosenEdge.source]?.label}</h3>
              <div
                className="relation-badge"
                style={{ background: colours[chosenEdge.type] }}
              >
                {chosenEdge.type.replace("_", " ")}
              </div>
              <h3>{labels[chosenEdge.target]?.label}</h3>
              <p>{chosenEdge.confidence.replaceAll("_", " ")}</p>
              {chosenEdge.citations?.map((id) => (
                <code key={id}>{id}</code>
              ))}
              {chosenEdge.evidence?.map((text, i) => (
                <blockquote key={i}>{text}</blockquote>
              ))}
            </>
          ) : chosenNode ? (
            <>
              <span className="insight-label">SELECTED LAW</span>
              <h3>{chosenNode.label}</h3>
              <p>
                {chosenNode.category} · {chosenNode.year || "Year unresolved"}
              </p>
              <p>{chosenNode.legal_status?.replaceAll("_", " ")}</p>
              <b>{nodeRelationships.length} relationships</b>
              <div className="node-relationship-list">
                {nodeRelationships.length ? (
                  nodeRelationships.map((edge, i) => {
                    const outgoing = edge.source === chosenNode.id;
                    const counterpart = labels[
                      outgoing ? edge.target : edge.source
                    ];
                    return (
                      <button
                        key={`${edge.source}-${edge.target}-${edge.type}-${i}`}
                        onClick={() =>
                          setSelected({ kind: "edge", value: edge })
                        }
                      >
                        <span>{outgoing ? "OUTGOING →" : "← INCOMING"}</span>
                        <i style={{ background: colours[edge.type] }}>
                          {edge.type.replace("_", " ")}
                        </i>
                        <strong>{counterpart?.label || "Unknown law"}</strong>
                        <small>{edge.confidence.replaceAll("_", " ")}</small>
                      </button>
                    );
                  })
                ) : (
                  <p>No resolved law-to-law relationships in this corpus.</p>
                )}
              </div>
            </>
          ) : (
            <>
              <Network />
              <h3>Select a law or arrow</h3>
              <p>
                Click a node to inspect the instrument, or an arrow to see the
                relationship and its source-page evidence.
              </p>
            </>
          )}
          <hr />
          <h4>Interpretation rules</h4>
          {graph.limitations.map((x) => (
            <p className="graph-rule" key={x}>
              <CircleAlert size={12} />
              {x}
            </p>
          ))}
        </aside>
      </div>
    </div>
  );
}

function EvidenceCard({ item, index }) {
  return (
    <article className="evidence-card">
      <div className="evidence-top">
        <span className={`status ${item.tone}`}>
          {item.tone === "amber"
            ? "PROPOSED"
            : item.tone === "green"
              ? "IN FORCE — UNVERIFIED"
              : "CORPUS GAP"}
        </span>
        <span>0{index + 1}</span>
      </div>
      <h4>{item.title}</h4>
      <p className="meta">{item.meta}</p>
      <blockquote>“{item.quote}”</blockquote>
      <button className="citation">
        <BookOpen size={14} />
        <span>{item.id}</span>
        <ArrowRight size={14} />
      </button>
    </article>
  );
}

function TraceGraph({ run }) {
  const citations = run.citations || [];
  const claims = run.claims || [];
  const citationMap = Object.fromEntries(
    citations.map((c) => [c.citation_id, c]),
  );
  return (
    <section className="trace-graph">
      <div className="trace-graph-question">
        <small>TRACE QUESTION</small>
        <b>{run.question || "Current trace"}</b>
      </div>
      <div className="trace-graph-flow">
        <span>produced</span>
      </div>
      <div className="trace-claim-nodes">
        {claims.map((claim, index) => (
          <article key={index} className={`trace-claim ${claim.status}`}>
            <div>
              <small>CLAIM {index + 1}</small>
              <em>{claim.status?.replace("_", " ")}</em>
            </div>
            <p>{claim.claim}</p>
            <div className="trace-sources">
              {claim.citation_ids?.length ? (
                claim.citation_ids.map((id) => {
                  const citation = citationMap[id];
                  return (
                    <span
                      className={citation?.validation_status || "invalid"}
                      key={id}
                    >
                      <BookOpen size={11} />
                      {citation?.title || id}
                      <small>
                        {citation?.section ? `§${citation.section} · ` : ""}
                        {citation?.validation_status || "not returned"}
                      </small>
                    </span>
                  );
                })
              ) : (
                <span className="invalid">
                  <CircleAlert size={11} />
                  No cited evidence
                </span>
              )}
            </div>
          </article>
        ))}
      </div>
      {(run.coverage_warnings || []).length > 0 && (
        <div className="trace-gap-node">
          <CircleAlert size={15} />
          <div>
            <small>COVERAGE GAPS</small>
            {run.coverage_warnings.map((gap, i) => (
              <p key={i}>{gap}</p>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

function TraceOutput({ run }) {
  return (
    <section className="history-output">
      <div className="notice">
        <ShieldCheck size={17} />
        <p>
          <b>{run.legal_status || "Status unverified"}</b> ·{" "}
          {run.validation?.verified_citations || 0}/
          {run.validation?.citation_count || 0} citations locally verified.
        </p>
      </div>
      <h2>{run.executive_conclusion}</h2>
      <div className="live-answer">{run.answer}</div>
      <h3>Structured claims</h3>
      <ul className="claim-list">
        {(run.claims || []).map((claim, i) => (
          <li key={i}>
            <span className={`claim-status ${claim.status}`}>
              {claim.status?.replace("_", " ")}
            </span>
            <p>{claim.claim}</p>
            <b>{claim.confidence}%</b>
          </li>
        ))}
      </ul>
      {(run.coverage_warnings || []).length > 0 && (
        <>
          <h3>Coverage warnings</h3>
          <ul className="warning-list">
            {run.coverage_warnings.map((warning, i) => (
              <li key={i}>
                <CircleAlert size={14} />
                {warning}
              </li>
            ))}
          </ul>
        </>
      )}
      <h3>Citations</h3>
      <div className="history-citations">
        {(run.citations || []).map((citation, i) => (
          <article className="live-citation" key={i}>
            <div>
              <span className={`dot ${citation.validation_status}`} />
              <b>{citation.title}</b>
            </div>
            <small>
              {citation.citation_id}
              {citation.section ? ` · §${citation.section}` : ""}
            </small>
            <blockquote>“{citation.supporting_excerpt}”</blockquote>
            <em>{citation.validation_status}</em>
          </article>
        ))}
      </div>
      <h3>Trace graph</h3>
      <TraceGraph run={run} />
    </section>
  );
}

function HistoryView() {
  const [data, setData] = useState(null);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/history")
      .then((r) =>
        r.json().then((x) => {
          if (!r.ok) throw new Error(x.detail);
          return x;
        }),
      )
      .then((x) => {
        setData(x);
        setSelected(x.runs[0] || null);
      })
      .catch((e) => setError(e.message));
  }, []);
  if (error)
    return (
      <div className="page-view">
        <div className="api-error">{error}</div>
      </div>
    );
  if (!data)
    return (
      <div className="page-view">
        <p>Loading successful traces…</p>
      </div>
    );
  return (
    <div className="page-view">
      <div className="eyebrow">
        <span />
        <b>SUCCESSFUL SAVANT TRACES</b>
      </div>
      <h1>History</h1>
      <p>
        Completed trace outputs bound to the current legislative corpus. Failed
        and incomplete runs are excluded.
      </p>
      {data.count === 0 ? (
        <div className="empty-state">
          <HistoryIcon />
          <h3>No successful traces yet</h3>
          <p>Completed traces will appear here automatically.</p>
        </div>
      ) : (
        <div className="history-layout">
          <aside className="run-list">
            {data.runs.map((run) => (
              <button
                key={run.question_key}
                className={
                  selected?.question_key === run.question_key ? "active" : ""
                }
                onClick={() => setSelected(run)}
              >
                <span>{run.question}</span>
                <small>
                  {run.created_at
                    ? new Date(run.created_at).toLocaleString()
                    : "Completion time unavailable"}
                </small>
                <em>
                  {run.provider?.model || "Savant"} ·{" "}
                  {run.provider?.latency_seconds
                    ? `${Math.round(run.provider.latency_seconds)}s`
                    : "cached"}
                </em>
              </button>
            ))}
          </aside>
          {selected && <TraceOutput run={selected} />}
        </div>
      )}
    </div>
  );
}

function BenchmarksView({ onTrace }) {
  const [data, setData] = useState(null);
  const [type, setType] = useState("reasoning");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [selectedIds, setSelectedIds] = useState(new Set());
  const [contextMode, setContextMode] = useState("domain");
  const [batchState, setBatchState] = useState(null);
  const [batchRunning, setBatchRunning] = useState(false);
  const [pastBatches, setPastBatches] = useState([]);
  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/benchmarks")
      .then((r) =>
        r.json().then((x) => {
          if (!r.ok) throw new Error(x.detail);
          return x;
        }),
      )
      .then(setData)
      .catch((e) => setError(e.message));
    fetch("http://127.0.0.1:8000/api/benchmarks/batches")
      .then((r)=>r.json()).then((x)=>setPastBatches(x.runs || [])).catch(()=>{});
  }, []);
  if (error && !data)
    return (
      <div className="page-view">
        <div className="api-error">{error}</div>
      </div>
    );
  if (!data)
    return (
      <div className="page-view">
        <p>Loading benchmark questions…</p>
      </div>
    );
  const group = data.groups.find((item) => item.type === type);
  const questions = group.questions.filter(
    (item) =>
      item.id.toLowerCase().includes(query.toLowerCase()) ||
      item.question.toLowerCase().includes(query.toLowerCase()),
  );
  function selectBatchSize(size) {
    const ids = group.questions.slice(0, size).map((item) => item.id);
    setSelectedIds(new Set(ids));
  }
  function toggleQuestion(id) {
    setSelectedIds((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }
  async function runBatch() {
    if (!selectedIds.size) return;
    setError(""); setBatchRunning(true); setBatchState({ status: "preflight", phase: "Estimating batch context…" });
    try {
      const request = { question_ids: [...selectedIds], context_mode: contextMode, reasoning_effort: "low", confirm_large_context: false };
      const preResponse = await fetch("http://127.0.0.1:8000/api/benchmarks/batches/preflight", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request) });
      const pre = await preResponse.json();
      if (!preResponse.ok) throw new Error(pre.detail || "Batch preflight failed");
      const cost = pre.pricing_configured ? ` Estimated maximum cost: $${pre.estimated_max_cost_usd}.` : " Pricing is not configured locally; check the SubQ console.";
      if (!window.confirm(`Send ${pre.question_count} selected questions in ${pre.requests} Savant request${pre.requests === 1 ? "" : "s"} using ${pre.context_configuration === "full_corpus" ? "the full corpus" : "up to eight relevant laws per group"} (up to ${pre.pages.toLocaleString()} pages per request)?${cost}\n\n${pre.risk}`)) { setBatchState(null); return; }
      const response = await fetch("http://127.0.0.1:8000/api/benchmarks/batches", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...request, confirm_large_context: true }) });
      const created = await response.json(); if (!response.ok) throw new Error(created.detail?.message || created.detail || "Batch creation failed");
      let job;
      do { await new Promise((resolve) => setTimeout(resolve, 2500)); const poll = await fetch(`http://127.0.0.1:8000/api/benchmarks/batches/${created.job_id}`); job = await poll.json(); setBatchState(job); } while (job.status === "queued" || job.status === "running");
      if (job.status === "error" || job.status === "partial") throw new Error(`${job.error}${job.status === "partial" ? ` ${job.completed_questions} completed answers were saved below.` : ""}${job.phase === "provider_outcome_unknown" ? " Tokens may have been consumed; the failed group was not retried." : ""}`);
      setBatchState(job);
      fetch("http://127.0.0.1:8000/api/benchmarks/batches").then((r)=>r.json()).then((x)=>setPastBatches(x.runs || [])).catch(()=>{});
    } catch (e) { setError(e.message); }
    finally { setBatchRunning(false); }
  }
  return (
    <div className="page-view">
      <div className="eyebrow">
        <span />
        <b>COMPETITION EVALUATION SUITE</b>
      </div>
      <h1>Benchmarks</h1>
      {error && <div className="api-error"><CircleAlert size={16}/><span>{error}</span></div>}
      <p>
        All {data.count} preserved questions. Expected answers remain isolated
        from model requests and are not exposed here.
      </p>
      <div className="benchmark-summary">
        <div>
          <b>50</b>
          <span>reasoning questions</span>
        </div>
        <div>
          <b>50</b>
          <span>binary decisions</span>
        </div>
        <div>
          <b>4</b>
          <span>context configurations</span>
        </div>
      </div>
      <div className="benchmark-toolbar">
        <div className="segment">
          <button
            className={type === "reasoning" ? "active" : ""}
            onClick={() => setType("reasoning")}
          >
            Reasoning
          </button>
          <button
            className={type === "decision" ? "active" : ""}
            onClick={() => setType("decision")}
          >
            Binary decisions
          </button>
        </div>
        <label>
          <Search size={16} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search questions"
          />
        </label>
      </div>
      <div className="batch-toolbar">
        <div><b>{selectedIds.size}</b><span> selected</span></div>
        <div className="batch-presets"><span>SELECT</span>{[10,20,30,50].map((size)=><button key={size} onClick={()=>selectBatchSize(size)}>{size}</button>)}<button onClick={()=>setSelectedIds(new Set())}>Clear</button></div>
        <label>Context <select value={contextMode} onChange={(e)=>setContextMode(e.target.value)}><option value="domain">Relevant laws (faster)</option><option value="full">Full corpus (experimental)</option></select></label>
        <button className="run batch-run" disabled={!selectedIds.size || batchRunning} onClick={runBatch}>{batchRunning?"Batch running…":`Run selected batch`} <ArrowRight size={14}/></button>
      </div>
      {batchState && <div className="batch-status"><b>{batchState.status === "completed" ? "Batch complete" : batchState.status === "partial" ? "Batch partially complete" : batchState.status === "error" ? "Batch failed" : batchState.phase?.replaceAll("_", " ")}</b><span>{batchState.completed_questions || batchState.result?.answers?.length || 0} of {batchState.preflight?.question_count || selectedIds.size} answers saved</span>{batchState.error&&<span>{batchState.error}</span>}{batchState.result?.provider&&<span>{batchState.result.provider.model} · {batchState.result.provider.usage?.prompt_tokens?.toLocaleString() || "—"} input tokens</span>}</div>}
      {pastBatches.length > 0 && <div className="batch-status"><b>Saved batch runs</b>{pastBatches.map((run)=><button key={run.job_id} onClick={async()=>{const response=await fetch(`http://127.0.0.1:8000/api/benchmarks/batches/${run.job_id}`);setBatchState(await response.json())}}>{run.status} · {run.completed_questions}/{run.question_ids.length} answers · {run.context_configuration?.replaceAll("_"," ")} · {run.job_id.slice(0,8)}</button>)}</div>}
      <div className="benchmark-list">
        {questions.map((item) => (
          <article key={item.id} className={selectedIds.has(item.id)?"selected":""}>
            <input type="checkbox" checked={selectedIds.has(item.id)} onChange={()=>toggleQuestion(item.id)} aria-label={`Select ${item.id}`}/>
            <span>{item.id}</span>
            <p>{item.question}</p>
            <button onClick={() => onTrace(item.question)}>
              Open in Ask LIT <ArrowRight size={14} />
            </button>
          </article>
        ))}
      </div>
      {batchState?.result?.answers?.length>0&&<section className="batch-results"><h2>Batch output</h2>{batchState.result.answers.map((answer)=><article key={answer.question_id}><div className="batch-answer-head"><b>{answer.question_id}</b><span>{answer.confidence}% confidence</span></div><h3>{answer.executive_conclusion}</h3><p>{answer.answer}</p><div>{answer.citations.map((citation)=><code className={citation.validation_status} key={citation.citation_id}>{citation.citation_id}</code>)}</div></article>)}</section>}
    </div>
  );
}

function App() {
  const [menu, setMenu] = useState(false);
  const [question, setQuestion] = useState(
    "What would change in section 214 if the Sixth Alteration Bill were enacted?",
  );
  const [tab, setTab] = useState("Analysis");
  const [liveResult, setLiveResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [jobPhase, setJobPhase] = useState("");
  const requestedView = new URLSearchParams(window.location.search).get("view");
  const [activeView, setActiveView] = useState(
    ["graph", "history", "benchmarks"].includes(requestedView)
      ? requestedView
      : "ask",
  );
  function openBenchmark(questionText) {
    setQuestion(questionText);
    setActiveView("ask");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  async function traceQuestion() {
    setLoading(true);
    setError("");
    setJobPhase("Checking cache and estimated usage…");
    try {
      const request = {
        question,
        context_mode: "full",
        reasoning_effort: "high",
      };
      const preResponse = await fetch(
        "http://127.0.0.1:8000/api/trace/preflight",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(request),
        },
      );
      const pre = await preResponse.json();
      if (!pre.cached) {
        const cost = pre.pricing_configured
          ? ` Estimated maximum cost: $${pre.estimated_max_cost_usd}.`
          : " API price variables are not configured; check your SubQ account.";
        if (
          !window.confirm(
            `This uncached question will send ${pre.documents} documents, ${pre.pages.toLocaleString()} pages and about ${pre.estimated_input_tokens.toLocaleString()} input tokens to Savant. ${pre.context_mode === "graph_scoped" ? "This conflict scan uses selected pages from graph-linked laws and is not exhaustive." : ""}${cost}\n\nProceed?`,
          )
        ) {
          setJobPhase("");
          setLoading(false);
          return;
        }
      }
      setLiveResult(null);
      setJobPhase(
        pre.cached
          ? "Loading validated cached result…"
          : pre.context_mode === "graph_scoped" ? "Savant is reviewing linked-law evidence…" : "Savant is reading the full corpus…",
      );
      const response = await fetch("http://127.0.0.1:8000/api/trace/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...request, confirm_large_context: true }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Trace request failed");
      let job;
      do {
        await new Promise((r) => setTimeout(r, 2000));
        const poll = await fetch(
          `http://127.0.0.1:8000/api/trace/jobs/${body.job_id}`,
        );
        job = await poll.json();
        if (job.preview && !job.result) setLiveResult(job.preview);
        setJobPhase(
          job.status === "running"
            ? pre.context_mode === "graph_scoped" ? "Savant is reviewing linked-law evidence…" : "Savant is reading the full corpus…"
            : job.phase,
        );
      } while (job.status === "queued" || job.status === "running");
      if (job.status === "error") throw new Error(job.error);
      setLiveResult(job.result);
      setJobPhase("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    const loadCached = async () => {
      try {
        const request = {
          question,
          context_mode: "full",
          reasoning_effort: "high",
        };
        const response = await fetch(
          "http://127.0.0.1:8000/api/trace/preflight",
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(request),
          },
        );
        const pre = await response.json();
        if (pre.cached) traceQuestion();
      } catch (e) {
        setError(e.message);
      }
    };
    loadCached();
  }, []);
  return (
    <div className="app-shell">
      <Sidebar
        open={menu}
        close={() => setMenu(false)}
        onSelect={setActiveView}
        activeView={activeView}
      />
      {menu && <div className="scrim" onClick={() => setMenu(false)} />}
      <main>
        <header>
          <button className="icon mobile" onClick={() => setMenu(true)}>
            <Menu />
          </button>
          <div className="breadcrumb">
            <span>ASK LIT</span>
            <i>/</i>
            <b>Constitutional impact analysis</b>
          </div>
          <div className="header-actions">
            <span className="verified">
              <ShieldCheck size={15} /> Evidence mode
            </span>
            <button className="icon">
              <Search size={18} />
            </button>
          </div>
        </header>
        <div className="content">
          {activeView === "graph" ? (
            <GraphView />
          ) : activeView === "history" ? (
            <HistoryView />
          ) : activeView === "benchmarks" ? (
            <BenchmarksView onTrace={openBenchmark} />
          ) : (
            <>
              <section className="hero">
                <div className="eyebrow">
                  <span />
                  <b>FULL-CONTEXT LEGISLATIVE INTELLIGENCE</b>
                </div>
                <h1>
                  Trace the law.
                  <br />
                  <em>See what changes.</em>
                </h1>
                <p>
                  Ask across Nigeria’s legislative history. LIT NG connects
                  provisions, amendments, institutions and obligations—with
                  every claim tied to evidence.
                </p>
                <div className="ask-box">
                  <textarea
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                  />
                  <div className="ask-controls">
                    <div>
                      <button>
                        <Library size={15} /> Full corpus{" "}
                        <ChevronDown size={14} />
                      </button>
                      <button>
                        <Zap size={15} /> Deep trace
                      </button>
                    </div>
                    <button
                      className="run"
                      onClick={traceQuestion}
                      disabled={loading}
                    >
                      {loading ? "Tracing 6,541 pages…" : "Trace question"}{" "}
                      {!loading && <ArrowRight size={16} />}
                    </button>
                  </div>
                </div>
                {jobPhase && (
                  <div className="job-progress">
                    <span className="spinner" />
                    <b>{jobPhase}</b>
                    <small>
                      Full-context runs can take several minutes. This page
                      updates automatically.
                    </small>
                  </div>
                )}
                {error && (
                  <div className="api-error">
                    <CircleAlert size={16} />
                    <span>{error}</span>
                  </div>
                )}
                <div className="suggestions">
                  <span>TRY</span>
                  <button
                    onClick={() =>
                      setQuestion(
                        "Compare pension obligations under the 2004 and 2014 Acts",
                      )
                    }
                  >
                    Compare pension Acts
                  </button>
                  <button
                    onClick={() =>
                      setQuestion(
                        "Trace agencies and statutory powers under the PIA 2021",
                      )
                    }
                  >
                    Trace PIA agencies
                  </button>
                  <button
                    onClick={() =>
                      setQuestion(
                        "Identify potential conflicts across the full corpus",
                      )
                    }
                  >
                    Find conflicts
                  </button>
                </div>
              </section>

              {liveResult && (
                <section className="result-panel live-result">
                  <div className="result-head">
                    <div>
                      <div className="result-icon">
                        <Sparkles />
                      </div>
                      <div>
                        <span>{liveResult.provider.model === "local_graph_review" ? liveResult.provider.finish_reason === "pending" ? "SOURCE-LINKED REVIEW · SAVANT ANALYSIS RUNNING" : "LOCAL GRAPH REVIEW · PROVIDER SCAN UNAVAILABLE" : "LIVE SAVANT ANALYSIS · LOCALLY VALIDATED"}</span>
                        <h2>{liveResult.executive_conclusion}</h2>
                      </div>
                    </div>
                    <div className="result-meta">
                      <span>
                        <i /> {liveResult.context.documents} documents
                      </span>
                      <span>
                        {liveResult.context.pages.toLocaleString()} pages
                      </span>
                      <span>
                        {liveResult.provider.usage?.prompt_tokens?.toLocaleString() ||
                          "—"}{" "}
                        input tokens
                      </span>
                    </div>
                  </div>
                  <div className="live-body">
                    <article className="answer">
                      <div className="notice">
                        <ShieldCheck size={17} />
                        <p>
                          <b>{liveResult.legal_status}</b> ·{" "}
                          {liveResult.validation.verified_citations}/
                          {liveResult.validation.citation_count} citations
                          verified against local page text.
                        </p>
                      </div>
                      <div className="live-answer">{liveResult.answer}</div>
                      <h3>Structured claims</h3>
                      <ul className="claim-list">
                        {liveResult.claims.map((claim, i) => (
                          <li key={i}>
                            <span className={`claim-status ${claim.status}`}>
                              {claim.status.replace("_", " ")}
                            </span>
                            <p>{claim.claim}</p>
                            <b>{claim.confidence}%</b>
                          </li>
                        ))}
                      </ul>
                      {liveResult.coverage_warnings.length > 0 && (
                        <>
                          <h3>Coverage warnings</h3>
                          <ul className="warning-list">
                            {liveResult.coverage_warnings.map((x, i) => (
                              <li key={i}>
                                <CircleAlert size={14} />
                                {x}
                              </li>
                            ))}
                          </ul>
                        </>
                      )}
                      <h3>Trace graph</h3>
                      <TraceGraph run={{ ...liveResult, question }} />
                    </article>
                    <aside className="live-citations">
                      <span className="insight-label">VERIFIED EVIDENCE</span>
                      {liveResult.citations.map((c, i) => (
                        <div className="live-citation" key={i}>
                          <div>
                            <span className={`dot ${c.validation_status}`} />
                            <b>{c.title}</b>
                          </div>
                          <small>
                            {c.citation_id}
                            {c.section ? ` · §${c.section}` : ""}
                          </small>
                          <blockquote>“{c.supporting_excerpt}”</blockquote>
                          <em>{c.validation_status}</em>
                        </div>
                      ))}
                    </aside>
                  </div>
                </section>
              )}

              {!liveResult && (
                <section className="result-panel">
                  <div className="result-head">
                    <div>
                      <div className="result-icon">
                        <Scale />
                      </div>
                      <div>
                        <span>DEMONSTRATION ANALYSIS</span>
                        <h2>Section 214 constitutional impact</h2>
                      </div>
                    </div>
                    <div className="result-meta">
                      <span>
                        <i /> 178 documents considered
                      </span>
                      <span>6,541 pages</span>
                      <span>3.26M estimated tokens</span>
                    </div>
                  </div>
                  <div className="tabs">
                    {["Analysis", "Evidence", "Trace map"].map((x) => (
                      <button
                        onClick={() => setTab(x)}
                        className={tab === x ? "active" : ""}
                        key={x}
                      >
                        {x}
                        {x === "Evidence" && <span>3</span>}
                      </button>
                    ))}
                  </div>
                  {tab === "Analysis" && (
                    <div className="analysis-grid">
                      <article className="answer">
                        <div className="notice">
                          <CircleAlert size={17} />
                          <p>
                            <b>Proposed law—not current law.</b> This analysis
                            describes the effect if the Sixth Alteration Bill
                            were enacted. Current legal force has not been
                            independently verified.
                          </p>
                        </div>
                        <h3>What the proposed change does</h3>
                        <p>
                          The Bill would replace the present single-force
                          structure in section 214 with a dual framework: the
                          existing Nigeria Police Force would remain, while each
                          state could establish a State Police Service under
                          additional legislation.
                        </p>
                        <div className="change">
                          <div className="change-line">
                            <span className="before">CURRENT</span>
                            <p>
                              One police force for Nigeria; no other police
                              force may be established for the Federation or any
                              part of it.
                            </p>
                          </div>
                          <div className="change-line">
                            <span className="after">PROPOSED</span>
                            <p>
                              A federal Nigeria Police Force <b>and</b>{" "}
                              provision for State Police Services, subject to
                              constitutional safeguards and implementing laws.
                            </p>
                          </div>
                        </div>
                        <h3>Legal dependencies</h3>
                        <ul className="dependency-list">
                          <li>
                            <Check />
                            <span>
                              <b>State legislation required</b>
                              <small>
                                A State House of Assembly would need to enact an
                                establishing law.
                              </small>
                            </span>
                          </li>
                          <li>
                            <Check />
                            <span>
                              <b>Federal framework affected</b>
                              <small>
                                The Police Act 2020 would require consequential
                                review.
                              </small>
                            </span>
                          </li>
                          <li>
                            <CircleAlert />
                            <span>
                              <b>Coverage limitation</b>
                              <small>
                                The Police Act 2020 is not present in this
                                corpus; dependency analysis is incomplete.
                              </small>
                            </span>
                          </li>
                        </ul>
                      </article>
                      <aside className="insight">
                        <span className="insight-label">TRACE SUMMARY</span>
                        <div className="metric">
                          <strong>4</strong>
                          <span>
                            constitutional
                            <br />
                            provisions touched
                          </span>
                        </div>
                        <div className="metric">
                          <strong>2</strong>
                          <span>
                            levels of
                            <br />
                            government
                          </span>
                        </div>
                        <div className="metric">
                          <strong>3</strong>
                          <span>
                            implementation
                            <br />
                            dependencies
                          </span>
                        </div>
                        <hr />
                        <h4>Confidence</h4>
                        <div className="confidence">
                          <div>
                            <span>Textual change</span>
                            <b>High</b>
                          </div>
                          <i>
                            <span />
                          </i>
                        </div>
                        <div className="confidence">
                          <div>
                            <span>Consequential effects</span>
                            <b>Medium</b>
                          </div>
                          <i className="medium">
                            <span />
                          </i>
                        </div>
                        <p className="insight-note">
                          Confidence reflects corpus coverage, not a judicial
                          conclusion.
                        </p>
                      </aside>
                    </div>
                  )}
                  {tab === "Evidence" && (
                    <div className="evidence-grid">
                      {evidence.map((x, i) => (
                        <EvidenceCard item={x} index={i} key={x.id} />
                      ))}
                    </div>
                  )}
                  {tab === "Trace map" && (
                    <div className="trace-map">
                      <div className="node primary">
                        <small>PROPOSED BILL</small>
                        <b>Sixth Alteration</b>
                        <span>Section 214</span>
                      </div>
                      <div className="connector">
                        <span>AMENDS</span>
                      </div>
                      <div className="node">
                        <small>CONSTITUTION</small>
                        <b>1999 Constitution</b>
                        <span>Federal police structure</span>
                      </div>
                      <div className="branches">
                        <div />
                        <div />
                      </div>
                      <div className="child-nodes">
                        <div className="node small">
                          <small>REQUIRES</small>
                          <b>State laws</b>
                        </div>
                        <div className="node small warning">
                          <small>REVIEW</small>
                          <b>Police Act 2020</b>
                        </div>
                      </div>
                    </div>
                  )}
                </section>
              )}

              <section className="corpus-strip">
                <div>
                  <span>VERIFIED LOCAL CORPUS</span>
                  <h3>Legislative coverage at a glance</h3>
                </div>
                <div className="stat">
                  <b>178</b>
                  <span>unique PDFs</span>
                </div>
                <div className="stat">
                  <b>6,541</b>
                  <span>source pages</span>
                </div>
                <div className="stat">
                  <b>1999–2026</b>
                  <span>legislative years</span>
                </div>
                <div className="stat warning">
                  <b>3</b>
                  <span>alteration Acts missing</span>
                </div>
              </section>
            </>
          )}
        </div>
        <footer>
          <span>
            LIT NG · Corpus v1 · Generated evidence must be verified before
            legal reliance.
          </span>
          <div>
            <i /> Local corpus connected
          </div>
        </footer>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
