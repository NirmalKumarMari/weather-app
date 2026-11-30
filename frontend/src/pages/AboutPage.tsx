// The PM Accelerator text below is copied word for word from the
// "Overview" section of https://www.linkedin.com/school/pmaccelerator/about/
const SERVICES: { name: string; text: string; link?: string }[] = [
  {
    name: 'PMA Pro',
    text: 'End-to-end product manager job hunting program that helps you master FAANG-level Product Management skills, conduct unlimited mock interviews, and gain job referrals through our largest alumni network. 25% of our offers came from tier 1 companies and get paid as high as $800K/year.',
  },
  {
    name: 'AI PM Bootcamp',
    text: 'Gain hands-on AI Product Management skills by building a real-life AI product with a team of AI Engineers, data scientists, and designers. We will also help you launch your product with real user engagement using our 100,000+ PM community and social media channels.',
  },
  {
    name: 'PMA Power Skills',
    text: 'Designed for existing product managers to sharpen their product management skills, leadership skills, and executive presentation skills',
  },
  {
    name: 'PMA Leader',
    text: 'We help you accelerate your product management career, get promoted to Director and product executive levels, and win in the board room.',
  },
  {
    name: '1:1 Resume Review',
    text: 'We help you rewrite your killer product manager resume to stand out from the crowd, with an interview guarantee. Get started by using our FREE killer PM resume template used by over 14,000 product managers.',
    link: 'https://www.drnancyli.com/pmresume',
  },
]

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
        <p>
          The Product Manager Accelerator Program is designed to support PM professionals through every stage of their careers. From students
          looking for entry-level jobs to Directors looking to take on a leadership role, our program has helped over hundreds of students
          fulfill their career aspirations.
        </p>
        <p>
          Our Product Manager Accelerator community are ambitious and committed. Through our program they have learnt, honed and developed new
          PM and leadership skills, giving them a strong foundation for their future endeavors.
        </p>
        <p>Here are the examples of services we offer. Check out our website (link under my profile) to learn more about our services.</p>
        <ul className="pma-services">
          {SERVICES.map((s) => (
            <li key={s.name}>
              🚀 <strong>{s.name}</strong>
              <br />
              {s.text}
              {s.link && (
                <>
                  {' '}
                  <a href={s.link} target="_blank" rel="noreferrer">{s.link}</a>
                </>
              )}
            </li>
          ))}
          <li>
            🚀 We also published over 500+ free training and courses. Please go to my YouTube channel{' '}
            <a href="https://www.youtube.com/c/drnancyli" target="_blank" rel="noreferrer">https://www.youtube.com/c/drnancyli</a> and Instagram
            @drnancyli to start learning for free today.
          </li>
        </ul>
        <p className="small">
          Source: <a href="https://www.linkedin.com/school/pmaccelerator/about/" target="_blank" rel="noreferrer">Product Manager Accelerator on LinkedIn</a>
          {' · '}
          Website: <a href="https://www.pmaccelerator.io/" target="_blank" rel="noreferrer">pmaccelerator.io</a>
        </p>
      </section>
    </>
  )
}
