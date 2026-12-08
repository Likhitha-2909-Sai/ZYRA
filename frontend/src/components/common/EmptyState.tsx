import React from "react";
import { LucideIcon } from "lucide-react";

interface Props {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<Props> = ({ icon: Icon, title, description, action }) => {
  return (
    <div className="dashboard-card p-10 text-center flex flex-col items-center justify-center">
      <div className="w-14 h-14 rounded-2xl bg-[#DDF7F2] text-[#0D7A72] flex items-center justify-center mb-4">
        <Icon className="w-7 h-7" />
      </div>
      <h3 className="text-lg font-bold text-[#0F172A] dark:text-white">{title}</h3>
      <p className="text-sm text-[#5B7083] dark:text-[#99F6E4]/80 max-w-md mt-1.5">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
};
