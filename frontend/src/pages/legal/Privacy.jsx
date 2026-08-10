import LegalPage, { NeedsReview } from './LegalPage'

export default function Privacy() {
  return (
    <LegalPage title="Privacy Policy">
      <NeedsReview />

      <p>
        This policy explains what NetaTrack collects from <em>you</em>, the visitor. It does not
        concern the public records about elected representatives that the platform publishes — those
        are covered by the <a className="underline" href="/disclaimer">Disclaimer</a>.
      </p>

      <h2>What we collect</h2>
      <ul>
        <li>
          <strong>If you create an account:</strong> your email address and display name, handled by
          Supabase Auth.
        </li>
        <li>
          <strong>If you save a scorecard:</strong> the ratings and notes you enter. These are
          private to your account and are never published, shared, or aggregated into public
          figures.
        </li>
        <li>
          <strong>If you use the AI assistant:</strong> a daily count of queries, to enforce the
          free-tier limit.
        </li>
        <li>
          <strong>Automatically:</strong> standard server logs, and cookies set by our advertising
          partner where advertising is enabled.
        </li>
      </ul>

      <h2>What we do not do</h2>
      <ul>
        <li>We do not sell your personal data.</li>
        <li>We do not publish your scorecards, ratings or notes.</li>
        <li>We do not build or publish a public profile of your political views.</li>
      </ul>

      <h2>Your rights</h2>
      <p>
        Under the Digital Personal Data Protection Act, 2023 you may request access to, correction
        of, or erasure of your personal data, and you may withdraw consent at any time. Write to the
        Grievance Officer listed on the{' '}
        <a className="underline" href="/grievance">
          Grievance
        </a>{' '}
        page. Deleting your account removes your scorecards and notes.
      </p>

      <h2>Third parties</h2>
      <p>
        We use Supabase for authentication and data storage, and a hosting provider for the
        application itself. Where advertising is enabled, our advertising partner may set cookies
        under its own privacy policy.
      </p>
    </LegalPage>
  )
}
