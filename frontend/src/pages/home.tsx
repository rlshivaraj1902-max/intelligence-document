import { Link } from "react-router-dom";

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
            12 <small>files indexed</small>
          </span>
          <span className="orbit-card card-two">
            98% <small>answer confidence</small>
          </span>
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
