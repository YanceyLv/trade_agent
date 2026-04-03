import { useState, type ReactNode } from "react";

type NavigationItem = {
  id: string;
  label: string;
};

type ConsoleLayoutProps = {
  systemName: string;
  systemTagline: string;
  navigationItems: NavigationItem[];
  activeView: string;
  onSelect: (view: string) => void;
  error: string | null;
  children: ReactNode;
};

function NavigationIcon({ id }: { id: string }) {
  if (id === "review") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M5 4h14v16H5z"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.7"
        />
        <path
          d="M8 8h8M8 12h8M8 16h5"
          fill="none"
          stroke="currentColor"
          strokeLinecap="round"
          strokeWidth="1.7"
        />
      </svg>
    );
  }

  if (id === "signals") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M4 17h4l3-6 3 4 2-3 4 5"
          fill="none"
          stroke="currentColor"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth="1.7"
        />
        <path
          d="M4 19h16"
          fill="none"
          stroke="currentColor"
          strokeLinecap="round"
          strokeWidth="1.7"
        />
      </svg>
    );
  }

  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M12 4l6 3.5v9L12 20l-6-3.5v-9z"
        fill="none"
        stroke="currentColor"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
      <path
        d="M12 4v16M6 7.5l12 9"
        fill="none"
        stroke="currentColor"
        strokeLinecap="round"
        strokeWidth="1.7"
      />
    </svg>
  );
}

export function ConsoleLayout({
  systemName,
  systemTagline,
  navigationItems,
  activeView,
  onSelect,
  error,
  children,
}: ConsoleLayoutProps) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className={`console-shell ${collapsed ? "is-collapsed" : ""}`}>
      <header className="console-topbar">
        <div className="console-topbar__brand">
          <p className="eyebrow">Console</p>
          <div className="console-topbar__wordmark">
            <h1>{systemName}</h1>
            <p>{systemTagline}</p>
          </div>
        </div>

        <div className="console-avatar" aria-hidden="true">
          <span />
        </div>
      </header>

      <div className="console-body">
        <aside className="console-sidebar">
          <button
            type="button"
            className="console-collapse"
            onClick={() => setCollapsed((current) => !current)}
            aria-label={collapsed ? "展开菜单栏" : "收起菜单栏"}
            title={collapsed ? "展开菜单栏" : "收起菜单栏"}
          >
            <span />
          </button>

          <nav className="console-nav" aria-label="Primary">
            {navigationItems.map((item) => {
              const isActive = item.id === activeView;

              return (
                <button
                  key={item.id}
                  type="button"
                  className={`console-nav-item ${isActive ? "is-active" : ""}`}
                  onClick={() => onSelect(item.id)}
                  title={item.label}
                >
                  <span className="console-nav-item__icon">
                    <NavigationIcon id={item.id} />
                  </span>
                  <strong>{item.label}</strong>
                </button>
              );
            })}
          </nav>
        </aside>

        <div className="console-content">
          {error ? <div className="error-banner">{error}</div> : null}
          <main className="console-main">{children}</main>
        </div>
      </div>
    </div>
  );
}
