import { Link } from 'react-router-dom'

export default function About() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <h1 className="text-2xl font-bold text-ink-900">About NetaTrack</h1>

      <div className="mt-6 space-y-4 text-sm leading-relaxed text-ink-700">
        <p>
          NetaTrack collects what the Indian government already publishes about elected
          representatives and puts it on one page: how often they attended, what they asked, what
          they declared they own, what their constituency fund was spent on, and how they have
          fared at the ballot.
        </p>

        <h2 className="mt-6 font-semibold text-ink-900">Four rules we hold ourselves to</h2>
        <ol className="ml-5 list-decimal space-y-2">
          <li>
            <strong>Every figure carries its source.</strong> If we cannot link a number to the
            record it came from, we do not publish the number.
          </li>
          <li>
            <strong>Declarations are not verdicts.</strong> Cases shown here are as declared by the
            candidate to the Election Commission. We never describe a person as having committed an
            offence.
          </li>
          <li>
            <strong>We link, we do not host.</strong> No speech, rally or interview is re-uploaded;
            every media entry opens the original publisher.
          </li>
          <li>
            <strong>Your scorecards stay yours.</strong> Ratings and notes you save are private and
            are never published or aggregated.
          </li>
        </ol>

        <h2 className="mt-6 font-semibold text-ink-900">What we are not</h2>
        <p>
          Not a news site, not an opinion platform, and not affiliated with any party or candidate.
          We publish data. The judgement is entirely yours.
        </p>

        <p className="pt-4">
          Found something wrong? Please tell the{' '}
          <Link to="/grievance" className="underline">
            Grievance Officer
          </Link>
          . We would rather pull a disputed figure than leave it standing.
        </p>
      </div>
    </div>
  )
}
