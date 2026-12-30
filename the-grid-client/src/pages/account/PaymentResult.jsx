import { Link, useSearchParams } from 'react-router'

// Anyone can open these addresses, so none of them says that the payment was received.
const RESULTS = {
  success: {
    title: 'Confirming your payment',
    text: 'SSLCommerz is confirming your payment. When it is done, you get a notification and My registrations says "Paid". This usually takes a minute.',
  },
  fail: {
    title: 'The payment failed',
    text: "The payment didn't go through. You are still registered, and you can try again from My registrations.",
  },
  cancel: {
    title: 'The payment was cancelled',
    text: 'You left the payment page before paying. You are still registered, and you can pay later from My registrations.',
  },
}

// `result` comes from the route
export default function PaymentResult({ result }) {
  const [params] = useSearchParams()
  const transaction = params.get('transaction_id')
  const { title, text } = RESULTS[result]
  return (
    <div className="max-w-[680px]">
      <title>{`${title} | The Grid`}</title>
      <h1>{title}</h1>
      <p>{text}</p>
      {transaction && <p className="text-sm text-muted">Transaction ID, in case you need to ask about it: {transaction}</p>}
      <Link className="primary" to="/me/registrations">My registrations</Link>
    </div>
  )
}
