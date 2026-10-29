import React from 'react';
import { ShieldAlert, AlertTriangle, WifiOff, Lock, RefreshCw } from 'lucide-react';

interface ErrorStateCardProps {
  status: string;
  errorCode: string | null;
  errorMessage: string | null;
  submittedUrl: string;
  onReset: () => void;
}

export const ErrorStateCard: React.FC<ErrorStateCardProps> = ({
  status,
  errorCode,
  errorMessage,
  submittedUrl,
  onReset,
}) => {
  const isBlocked = status === 'BLOCKED' || errorCode === 'ACCESS_RESTRICTED';
  const isTimeout = errorCode === 'TIMEOUT' || (errorMessage && errorMessage.toLowerCase().includes('timeout'));
  const isSSRF = errorCode && (errorCode.includes('SSRF') || errorCode.includes('FORBIDDEN_HOST'));

  const getConfig = () => {
    if (isBlocked) {
      return {
        icon: Lock,
        border: 'border-amber-500/30',
        bg: 'bg-amber-500/10',
        text: 'text-amber-400',
        title: 'Target Website Restricted Automated Access',
        subtitle: 'Anti-Bot Protection or CAPTCHA Detected',
        defaultMsg:
          'The destination server denied public inspection or triggered an anti-bot challenge (such as Cloudflare, Akamai, or Amazon CAPTCHA). In strict compliance with security standards, ShopShield AI does not bypass bot protections or access controls.',
      };
    }
    if (isTimeout) {
      return {
        icon: WifiOff,
        border: 'border-rose-500/30',
        bg: 'bg-rose-500/10',
        text: 'text-rose-400',
        title: 'Connection Timed Out',
        subtitle: 'Server Did Not Respond',
        defaultMsg:
          'The target web server took too long to respond to public connection requests. The website may be down, experiencing heavy load, or filtering automated traffic.',
      };
    }
    if (isSSRF) {
      return {
        icon: ShieldAlert,
        border: 'border-rose-500/40',
        bg: 'bg-rose-500/10',
        text: 'text-rose-400',
        title: 'Security Boundary Triggered (SSRF Protection)',
        subtitle: 'Non-Public or Restricted IP Destination',
        defaultMsg:
          'The requested host resolves to a private IP, loopback interface, internal service, or cloud metadata endpoint. Connections to private network destinations are strictly forbidden.',
      };
    }
    return {
      icon: AlertTriangle,
      border: 'border-rose-500/30',
      bg: 'bg-rose-500/10',
      text: 'text-rose-400',
      title: 'Analysis Error',
      subtitle: errorCode || 'Processing Failed',
      defaultMsg: errorMessage || 'An unexpected error occurred while analyzing the provided URL.',
    };
  };

  const config = getConfig();
  const IconComp = config.icon;

  return (
    <div className="py-12 px-4 max-w-2xl mx-auto text-center">
      <div className={`bg-navy-900 border ${config.border} rounded-2xl p-8 shadow-2xl relative space-y-6`}>
        <div className={`w-16 h-16 rounded-2xl ${config.bg} border ${config.border} flex items-center justify-center mx-auto`}>
          <IconComp className={`w-8 h-8 ${config.text}`} />
        </div>

        <div className="space-y-2">
          <span className={`text-xs font-mono font-semibold uppercase px-2.5 py-0.5 rounded border ${config.bg} ${config.text} ${config.border}`}>
            {config.subtitle}
          </span>
          <h3 className="text-xl font-bold text-white tracking-tight">
            {config.title}
          </h3>
          <p className="text-xs font-mono text-slate-400 truncate max-w-md mx-auto px-3 py-1.5 bg-navy-950 rounded-lg border border-navy-800">
            {submittedUrl}
          </p>
        </div>

        <div className="p-4 rounded-xl bg-navy-950/80 border border-navy-800/80 text-xs sm:text-sm text-slate-300 text-left leading-relaxed">
          {errorMessage || config.defaultMsg}
        </div>

        <div className="pt-2 flex justify-center">
          <button
            onClick={onReset}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-brand-600 to-blue-700 hover:from-brand-500 hover:to-blue-600 text-white font-medium text-sm transition shadow-lg shadow-brand-500/20"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Analyze Another Product</span>
          </button>
        </div>
      </div>
    </div>
  );
};
