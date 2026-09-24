import { Link } from "react-router-dom";

const dashboardStats = [
  { label: "Indexed files", value: "24", trend: "+6 this week" },
  { label: "AI answers", value: "1.2k", trend: "+18% quality" },
  { label: "Knowledge health", value: "96%", trend: "Stable" },
];

const focusAreas = [
  "Research briefs ready in under 2 minutes",
  "Semantic search covers 11 active document groups",
  "Export workflows are synchronized to PDF, DOCX, and Markdown",
];

const teamActivity = [
  { title: "Policy review", time: "Today · 09:15" },
  { title: "Client brief synthesis", time: "Today · 12:30" },
  { title: "Meeting notes summary", time: "Yesterday · 17:40" },
];

function Home() {
  return (
    <div className="home-page">
      <section className="home-hero">
        <div className="hero-copy">
          <span className="eyebrow">The knowledge layer for your team</span>
          <h1>
            Turn scattered files into <em>clear decisions.</em>
          </h1>
          <p>
            Search, understand, and talk to every document in one calm,
            intelligent workspace.
          </p>
          <div className="hero-actions">
            <Link to="/documents" className="primary-action">
              Open document library <span>↗</span>
            </Link>
            <Link to="/chat" className="secondary-action">
              Ask the AI <span>✦</span>
            </Link>
          </div>
        </div>
        <div className="hero-orbit" aria-hidden="true">
          <div className="orbit-core">✦</div>
          <span className="orbit-card card-one">
            24 <small>files indexed</small>
          </span>
          <span className="orbit-card card-two">
            96% <small>answer confidence</small>
          </span>
        </div>
      </section>

      <section className="home-analytics-grid">
        {dashboardStats.map((stat) => (
          <div key={stat.label} className="home-analytics-card">
            <span>{stat.label}</span>
            <strong>{stat.value}</strong>
            <small>{stat.trend}</small>
          </div>
        ))}
      </section>

      <section className="home-intelligence-panel">
        <div className="panel-header">
          <div>
            <span className="eyebrow">Operational view</span>
            <h2>Workspace intelligence</h2>
          </div>
          <button type="button" className="mini-action">
            View insights
          </button>
        </div>

        <div className="home-intelligence-body">
          <div className="insight-summary">
            <div className="ring-meter">
              <div className="ring-meter-inner">
                <strong>86%</strong>
                <span>retrieval match</span>
              </div>
            </div>
            <div className="insight-copy">
              <p>
                The system is surfacing highly relevant chunks from recent
                legal, product, and research materials with consistent
                confidence.
              </p>
              <ul>
                {focusAreas.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="activity-stack">
            <h3>Latest activity</h3>
            {teamActivity.map((item) => (
              <div key={item.title} className="activity-item">
                <span className="activity-dot" />
                <div>
                  <strong>{item.title}</strong>
                  <small>{item.time}</small>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <div className="home-section-heading">
        <div>
          <span className="eyebrow">Built for momentum</span>
          <h2>Everything you need to move from file to insight.</h2>
        </div>
        <span className="section-number">01 / 03</span>
      </div>
      <div className="feature-grid">
        <Link to="/documents" className="feature-card feature-coral">
          <span className="feature-number">01</span>
          <div className="feature-icon">◫</div>
          <h2>Document library</h2>
          <p>
            Upload and organize your source material with structure that stays
            out of your way.
          </p>
          <span className="feature-link">Explore library ↗</span>
        </Link>
        <Link to="/chat" className="feature-card feature-aqua">
          <span className="feature-number">02</span>
          <div className="feature-icon">✦</div>
          <h2>AI conversations</h2>
          <p>
            Ask natural questions and see the evidence behind every useful
            answer.
          </p>
          <span className="feature-link">Start a conversation ↗</span>
        </Link>
        <Link to="/documents" className="feature-card feature-lilac">
          <span className="feature-number">03</span>
          <div className="feature-icon">⌁</div>
          <h2>Semantic search</h2>
          <p>
            Find meaning across your knowledge base, not just the exact words
            you remember.
          </p>
          <span className="feature-link">Search your knowledge ↗</span>
        </Link>
      </div>
    </div>
  );
}

export default Home;
