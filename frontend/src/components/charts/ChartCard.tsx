import React from "react";

interface Props {
  title: string;
  subtitle?: string;
  badge?: string;
  children: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}

export const ChartCard: React.FC<Props> = ({
  title,
  subtitle,
  badge,
  children,
  action,
  className = "",
}) => {
  return (
    <div className={`dashboard-card p-5 flex flex-col ${className}`}>
      <div className="flex items-start justify-between gap-3 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-bold text-sm sm:text-base text-[#0F172A] dark:text-white">{title}</h3>
            {badge && (
              <span className="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full bg-[#DDF7F2] text-[#0D7A72]">
                {badge}
              </span>
            )}
          </div>
          {subtitle && (
            <p className="text-xs text-[#5B7083] dark:text-[#99F6E4]/75 mt-0.5">{subtitle}</p>
          )}
        </div>
        {action}
      </div>
      <div className="flex-1 min-h-[240px] w-full">{children}</div>
    </div>
  );
};
