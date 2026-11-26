"use client"
import { useState } from "react";
import CostTab from "./CostTab";
import ImmigrationTab from "./ImmigrationTab";

export default function Home() {
  const [activeTab, setActiveTab] = useState("cost");

  return (
    <main>
      <h1>Assignment cost estimate</h1>
      <button onClick={() => setActiveTab("cost")}>Cost Estimate</button>
      <button onClick={() => setActiveTab("immigration")}>Immigration</button>

      {activeTab === "cost" && <CostTab />}
      {activeTab === "immigration" && <ImmigrationTab />}
    </main>
  );
}
    
