import LegalPage, { NeedsReview } from './LegalPage'

export default function Disclaimer() {
  return (
    <LegalPage title="Disclaimer">
      <NeedsReview />

      <p>
        NetaTrack is an informational platform. It aggregates and presents information that is
        already public, published by government bodies and recognised civic-data organisations.
      </p>

      <h2>Where the data comes from</h2>
      <ul>
        <li>Parliament attendance, questions and debates — PRS India and Sansad records</li>
        <li>Declared assets, liabilities and criminal cases — affidavits filed with the Election Commission of India, as compiled by ADR / MyNeta</li>
        <li>Constituency development funds — the MPLADS portal</li>
        <li>Election results — Election Commission of India records</li>
      </ul>

      <h2>On criminal cases</h2>
      <p>
        Any case shown on this platform is reproduced as <strong>self-declared by the candidate in
        their election affidavit</strong>. A declaration in an affidavit is not a conviction. Unless
        the record explicitly states a conviction, no finding of guilt has been made by any court.
        NetaTrack does not allege that any person has committed any offence.
      </p>

      <h2>On accuracy</h2>
      <p>
        We reproduce official records as published and link to the original in every case. Source
        portals are occasionally incomplete, delayed or internally inconsistent, and our own
        collection can carry errors. Where a figure here differs from the source, the source
        governs. If you find a mistake, please report it and we will correct or remove the entry.
      </p>

      <h2>On media</h2>
      <p>
        NetaTrack does not host, mirror, or re-upload any video or audio. Media entries are links
        that open the original publisher&apos;s page, and all rights remain with that publisher.
      </p>

      <h2>No opinion</h2>
      <p>
        NetaTrack expresses no view on the character, integrity or fitness of any individual, and
        is not affiliated with any political party, candidate or campaign. Nothing here is an
        endorsement or a criticism. All conclusions are yours to draw.
      </p>
    </LegalPage>
  )
}
