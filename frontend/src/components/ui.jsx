import { X, Loader2 } from 'lucide-react'

export function Card({ className = '', children }) {
  return (
    <div className={`bg-white rounded-2xl shadow-sm border border-sand-200 ${className}`}>
      {children}
    </div>
  )
}

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  ...props
}) {
  const variants = {
    primary: 'bg-camp-600 hover:bg-camp-700 text-white shadow-sm',
    ember: 'bg-ember-400 hover:bg-ember-500 text-white shadow-sm',
    ghost: 'bg-transparent hover:bg-sand-100 text-camp-800',
    outline: 'bg-white border border-sand-300 hover:bg-sand-50 text-camp-800',
    danger: 'bg-rose-500 hover:bg-rose-600 text-white',
  }
  const sizes = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-4 py-2.5 text-sm',
    lg: 'px-5 py-3 text-base',
  }
  return (
    <button
      className={`rounded-xl font-semibold inline-flex items-center justify-center gap-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}

export function Field({ label, hint, children }) {
  return (
    <label className="block">
      {label && (
        <span className="block text-sm font-semibold text-camp-800 mb-1">{label}</span>
      )}
      {children}
      {hint && <span className="block text-xs text-camp-500 mt-1">{hint}</span>}
    </label>
  )
}

export function Input({ className = '', ...props }) {
  return (
    <input
      className={`w-full px-3.5 py-2.5 rounded-xl border border-sand-300 bg-white text-camp-900 placeholder:text-camp-300 focus:outline-none focus:ring-2 focus:ring-camp-400 focus:border-transparent transition ${className}`}
      {...props}
    />
  )
}

export function Badge({ children, color = 'camp' }) {
  const colors = {
    camp: 'bg-camp-100 text-camp-700',
    ember: 'bg-ember-100 text-ember-600',
    rose: 'bg-rose-100 text-rose-600',
    slate: 'bg-sand-200 text-camp-800',
  }
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold ${colors[color]}`}>
      {children}
    </span>
  )
}

export function Spinner({ className = '' }) {
  return <Loader2 className={`animate-spin ${className}`} />
}

export function EmptyState({ icon: Icon, title, subtitle }) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-12 px-6 text-camp-400">
      {Icon && <Icon className="w-14 h-14 mb-3 text-sand-300" />}
      <p className="text-lg font-semibold text-camp-600">{title}</p>
      {subtitle && <p className="text-sm mt-1 max-w-xs">{subtitle}</p>}
    </div>
  )
}

export function Modal({ open, onClose, title, children, maxWidth = 'max-w-lg' }) {
  if (!open) return null
  return (
    <div
      className="fixed inset-0 z-40 flex items-start justify-center p-4 sm:p-8 bg-camp-900/40 backdrop-blur-sm overflow-y-auto"
      onClick={onClose}
    >
      <div
        className={`animate-pop w-full ${maxWidth} bg-sand-50 rounded-2xl shadow-xl my-auto`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-sand-200">
          <h3 className="text-lg font-bold text-camp-800">{title}</h3>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-camp-500 hover:bg-sand-200 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  )
}
