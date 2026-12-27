const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function isValidEmail(email) {
  if (typeof email !== 'string') return false
  return EMAIL_REGEX.test(email.trim())
}

export function isValidPhone(phone) {
  if (typeof phone !== 'string') return false
  const cleaned = phone.trim()
  return /^\d{1,10}$/.test(cleaned)
}

export function isNonNumericText(value) {
  if (typeof value !== 'string') return false
  const cleaned = value.trim()
  if (!cleaned) return false
  return !/^\d+$/.test(cleaned)
}
