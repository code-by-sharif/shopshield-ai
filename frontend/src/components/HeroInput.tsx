import React, { useState } from 'react';
import { Search, ShieldAlert, CheckCircle2, Lock, AlertCircle } from 'lucide-react';

interface HeroInputProps {
  onSubmit: (url: string) => void;
  isLoading: boolean;
}

export const HeroInput: React.FC<HeroInputProps> = ({ onSubmit, isLoading }) => {
  const [url, setUrl] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setValidationError(null);

    const trimmed = url.trim();
    if (!trimmed) {
      setValidationError('Please enter a product web page URL.');
      return;
    }

    try {
      const parsed = new URL(trimmed);
      if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
        setValidationError('Only HTTP and HTTPS URLs are supported (e.g., https://example.com/product).');
        return;
      }
      if (!parsed.hostname || !parsed.hostname.includes('.')) {
        setValidationError('Please provide a complete domain name.');
        return;
      }
    } catch {
      setValidationError('The entered text is not a valid URL format. Please include http:// or https://');
      return;
    }

    onSubmit(trimmed);
  };

  return (
    <section className="py-12 sm:py-16 px-4 sm:px-6 lg:px-8 max-w-4xl mx-auto">
      <div className="text-center space-y-4 mb-8">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-brand-500/10 text-brand-accent border border-brand-500/20">
          <Lock className="w-3.5 h-3.5" />
          <span>Real-Time E-Commerce Verification &amp; Risk Engine</span>
        </div>
        
        <h1 className="text-3xl sm:text-5xl font-extrabold text-white tracking-tight leading-tight">
          Verify Product Trust <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 via-brand-accent to-blue-200">
            Before You Checkout
          </span>
        </h1>
        
        <p className="text-slate-400 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
          ShopShield AI analyzes real product pages, public pricing, seller identity, structured metadata, and technical security signals to help online shoppers detect purchase risks.
        </p>
      </div>

      <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-2xl shadow-black/40">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <label htmlFor="product-url-input" className="block text-sm font-medium text-slate-200 text-left">
              Product Page URL
            </label>
            <div className="relative">
              <input
                id="product-url-input"
                type="text"
                value={url}
                onChange={(e) => {
                  setUrl(e.target.value);
                  if (validationError) setValidationError(null);
                }}
                disabled={isLoading}
                placeholder="https://example.com/products/item-name"
                className={`w-full bg-navy-950 border ${
                  validationError ? 'border-rose-500/80 focus:ring-rose-500' : 'border-navy-700 focus:border-brand-500 focus:ring-brand-500'
                } rounded-xl px-4 py-3.5 text-sm sm:text-base text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-navy-900 transition disabled:opacity-50 font-mono`}
                aria-describedby={validationError ? "url-error" : undefined}
                autoFocus
              />
              <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center">
                <Search className="w-5 h-5 text-slate-500" />
              </div>
            </div>
          </div>

          {validationError && (
            <div id="url-error" className="flex items-center gap-2 text-rose-400 text-xs sm:text-sm bg-rose-500/10 border border-rose-500/20 rounded-lg p-3 text-left">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{validationError}</span>
            </div>
          )}

          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <button
              type="submit"
              disabled={isLoading || !url.trim()}
              className="flex-1 bg-gradient-to-r from-brand-600 to-blue-700 hover:from-brand-500 hover:to-blue-600 text-white font-medium py-3.5 px-6 rounded-xl transition duration-150 flex items-center justify-center gap-2 shadow-lg shadow-brand-600/20 disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2 focus:ring-offset-navy-900"
            >
              <Search className="w-4 h-4" />
              <span>Analyze Product Risk</span>
            </button>
            {url && (
              <button
                type="button"
                onClick={() => {
                  setUrl('');
                  setValidationError(null);
                }}
                disabled={isLoading}
                className="px-4 py-3.5 text-sm text-slate-400 hover:text-slate-200 border border-navy-700 rounded-xl hover:bg-navy-800 transition"
              >
                Clear
              </button>
            )}
          </div>
        </form>

        <div className="mt-6 pt-6 border-t border-navy-800/80 text-left space-y-3">
          <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
            Analysis Guidelines &amp; Scope:
          </div>
          <ul className="text-xs text-slate-400 space-y-1.5 list-none">
            <li className="flex items-start gap-2">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
              <span>Supports public, unauthenticated e-commerce web pages containing product markup.</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
              <span>Inspects Schema.org JSON-LD, OpenGraph tags, transport security, and seller identity.</span>
            </li>
            <li className="flex items-start gap-2">
              <ShieldAlert className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
              <span>Sites protected by anti-bot verification, CAPTCHAs, or login walls cannot be crawled and will be honestly reported.</span>
            </li>
          </ul>
        </div>
      </div>

      <div className="mt-8 p-4 rounded-xl bg-navy-900/40 border border-navy-800/60 text-xs text-slate-500 text-center max-w-2xl mx-auto space-y-1">
        <p className="font-semibold text-slate-400">Strict Privacy &amp; Academic Integrity Notice</p>
        <p>
          ShopShield AI does not store user data or fabricate sample scores. Every result is computed in real time from the exact submitted public URL.
        </p>
      </div>
    </section>
  );
};
