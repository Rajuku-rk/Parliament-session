export const HOUSES = ['Lok Sabha', 'Rajya Sabha', 'MLA', 'MLC']

export const PROMISE_STATUS = {
  fulfilled: { label: 'Fulfilled', icon: '✅', className: 'bg-green-100 text-green-800' },
  partial: { label: 'Partial', icon: '🔸', className: 'bg-amber-100 text-amber-800' },
  pending: { label: 'Pending', icon: '⏳', className: 'bg-ink-100 text-ink-700' },
  broken: { label: 'Not met', icon: '❌', className: 'bg-red-100 text-red-800' },
  unknown: { label: 'Unverified', icon: '❓', className: 'bg-ink-100 text-ink-500' },
}

export const MEDIA_TYPE_LABELS = {
  rally: 'Rally',
  interview: 'Interview',
  parliament_speech: 'Parliament speech',
  press_conference: 'Press conference',
  debate: 'Debate',
  other: 'Other',
}

/** Rule #3: criminal data is always framed as a declaration, never a verdict. */
export const CRIMINAL_DISCLAIMER =
  'These cases are as self-declared by the candidate in their Election Commission ' +
  'affidavit. A declaration is not a conviction, and no court judgment is implied. ' +
  'NetaTrack expresses no opinion on any individual.'

export const GENERAL_DISCLAIMER =
  'All figures are drawn from publicly available official records. NetaTrack ' +
  'publishes data only and expresses no opinion. All conclusions are yours to draw.'
