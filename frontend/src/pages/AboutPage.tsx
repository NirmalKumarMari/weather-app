export default function AboutPage() {
  return (
    <>
      <section className="card">
        <h2>About this app</h2>
        <p>
          <strong>Traveler's Weather</strong> was built by <strong>Nirmal Kumar Marimuthu</strong> as the full-stack technical assessment
          (Tech Assessment #1 Frontend + #2 Backend) for the AI Engineer Intern role at PM Accelerator.
        </p>
        <ul>
          <li>Search by city, zip/postal code, landmark or GPS coordinates, or use your current location.</li>
          <li>Live conditions, 5-day forecast, UV, wind, rain chance, air quality and "what to pack" tips.</li>
          <li>Save trips (location + date range) with full create, read, update and delete, plus export to JSON, CSV, XML, Markdown and PDF.</li>
          <li>Maps (Leaflet + OpenStreetMap) and YouTube travel videos for each location.</li>
        </ul>
        <p className="muted small">Stack: React + Vite + TypeScript frontend; Python FastAPI + SQLModel + SQLite backend; Open-Meteo, Nominatim and YouTube Data APIs.</p>
      </section>

      <section className="card pm-accelerator" id="pm-accelerator">
        <h2>About PM Accelerator</h2>
        {/* ======================================================================
            TODO (Nirmal): PLACEHOLDER. Paste the official company description
            from PM Accelerator's LinkedIn page ("Product Manager Accelerator")
            here. Do not edit it; use their exact wording.
            ====================================================================== */}
        <div className="placeholder" role="note">
          <strong>[PLACEHOLDER: PM Accelerator description]</strong>
          <p>The official description from PM Accelerator's LinkedIn page will go here.</p>
        </div>
        <p className="small">
          Learn more on <a href="https://www.linkedin.com/company/pmaccelerator/" target="_blank" rel="noreferrer">PM Accelerator's LinkedIn page</a>.
        </p>
      </section>
    </>
  )
}
