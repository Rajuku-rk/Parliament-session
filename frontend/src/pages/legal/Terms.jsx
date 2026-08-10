import LegalPage, { NeedsReview } from './LegalPage'

export default function Terms() {
  return (
    <LegalPage title="Terms of Use">
      <NeedsReview />

      <p>By using NetaTrack you agree to these terms.</p>

      <h2>What this platform is</h2>
      <p>
        NetaTrack is an informational service that aggregates publicly available government records
        about elected representatives. It is not a news service, not a political campaign tool, and
        not affiliated with any party or candidate.
      </p>

      <h2>Permitted use</h2>
      <ul>
        <li>You may read, cite and share information from the platform with attribution to the original source.</li>
        <li>You may not scrape the platform at volume, or resell the data as your own product.</li>
        <li>You may not present information from this platform in a way that misrepresents what the underlying record says — in particular, an affidavit declaration must not be described as a conviction.</li>
      </ul>

      <h2>Accounts</h2>
      <p>
        You are responsible for activity under your account. Scorecards and notes you save are
        private to you. We may suspend accounts used to abuse the service.
      </p>

      <h2>Accuracy and liability</h2>
      <p>
        Information is provided as-is, reproduced from official sources that may themselves be
        incomplete or delayed. To the extent permitted by law, NetaTrack accepts no liability for
        decisions taken on the basis of information found here. Where our figure differs from the
        linked source, the source governs.
      </p>

      <h2>Intermediary status</h2>
      <p>
        In respect of user-submitted content, NetaTrack acts as an intermediary under the
        Information Technology Act, 2000. Complaints about content should go to the Grievance
        Officer.
      </p>

      <h2>Changes</h2>
      <p>We may update these terms; continued use after an update constitutes acceptance.</p>
    </LegalPage>
  )
}
