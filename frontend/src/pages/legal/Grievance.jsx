import LegalPage, { NeedsReview } from './LegalPage'

export default function Grievance() {
  return (
    <LegalPage title="Grievance Officer">
      <NeedsReview />

      <p>
        In accordance with the Information Technology Act, 2000 and the rules made under it, the
        contact details of the Grievance Officer are published below.
      </p>

      {/* TODO before launch: a real name, a monitored address and a working
          email are legally required here. Placeholders must not ship. */}
      <div className="rounded-lg border border-ink-200 bg-white p-4">
        <dl className="space-y-2 text-sm">
          <div>
            <dt className="text-xs text-ink-400">Name</dt>
            <dd className="text-ink-400 italic">[ to be filled in before launch ]</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-400">Designation</dt>
            <dd className="text-ink-800">Grievance Officer, NetaTrack</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-400">Email</dt>
            <dd className="text-ink-400 italic">[ to be filled in before launch ]</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-400">Address</dt>
            <dd className="text-ink-400 italic">[ to be filled in before launch ]</dd>
          </div>
        </dl>
      </div>

      <h2>What to write in</h2>
      <ul>
        <li>A figure on this platform does not match the official record</li>
        <li>A record concerning you is out of date, incomplete or wrongly attributed</li>
        <li>A media link points to content that has been taken down or misattributed</li>
        <li>A request concerning your own personal data under the DPDP Act, 2023</li>
      </ul>

      <h2>What happens next</h2>
      <p>
        We acknowledge complaints within 24 hours and aim to resolve them within 15 days. Where a
        figure is disputed and we cannot verify it against the source, we remove it pending
        verification rather than leave it up.
      </p>
    </LegalPage>
  )
}
