"use client"
import { useState } from "react";
import CostTab from "./CostTab";
import ImmigrationTab from "./ImmigrationTab";
import AgentTab from "./AgentTab";

export default function Home() {
  const [activeTab, setActiveTab] = useState("cost");

  return (
    <main>
      <h1>Assignment cost estimate</h1>
      <button onClick={() => setActiveTab("cost")}>Cost Estimate</button>
      <button onClick={() => setActiveTab("immigration")}>Immigration</button>
      <button onClick={() => setActiveTab("agent")}>Ask the agent</button>

      {activeTab === "cost" && <CostTab />}
      {activeTab === "immigration" && <ImmigrationTab />}
      {activeTab === "agent" && <AgentTab />}
    </main>
  );
}
    
