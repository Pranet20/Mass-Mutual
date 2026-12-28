// Once creation succeeds, retries must address only the saved ticket.
export async function submitClaim(api, payload, receipt, savedId) {
  let ticketId = savedId
  if (!ticketId) {
    const { data } = await api.post('/api/tickets/create', payload)
    ticketId = data?.ticket_id
    if (!ticketId) throw new Error('No ticket confirmation')
  }
  if (receipt) {
    const form = new FormData()
    form.append('file', receipt)
    try {
      await api.post('/api/tickets/' + encodeURIComponent(ticketId) + '/attachment', form)
    } catch (error) {
      const detail = error.response?.data?.detail
      return { ticketId, receiptError: typeof detail === 'string' && detail ? detail : 'Receipt upload unconfirmed.' }
    }
  }
  return { ticketId }
}
