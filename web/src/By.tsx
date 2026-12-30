/** On everything that can be heard: a recording of somebody real, or a synthetic voice. */
export const By = ({ who, doubted }: { who: "Person" | "AI" | "AI 2"; doubted?: boolean }) =>
  <small className={who === "Person" ? "by real" : "by"}>{who}{doubted && ", not sure"}</small>;
