"use client"
import { useState, Fragment } from "react";

const sections = [
  {
    title: "Home pay",
    rows: [
      { label: "Home pay", key: "home_pay" },
      { label: "Net home pay", key: "net_home_pay" },
    ],
  },
  {
    title: "Assignment benefits",
    rows: [
      {label: "Benefits", key: "benefits"},
      {label: "Exempt", key: "exempt"},
      {label: "Taxable benefits", key: "taxable_benefits"},
    ],
  },
  {
    title: "UK tax",
    rows: [
      {label: "Taxable income", key: "taxable_income"},
      {label: "UK tax", key: "uk_tax"},
      {label: "Employer charges", key: "employer_charges"},
    ],
  },
  {
    title: "Hypothetical Swiss deductions",
    rows: [
      {label: "Hypothetical deductions", key: "hypothetical_deductions"},
    ],
  },
  {
    title: "Result",
    rows: [
      {label: "Total employer cost", key: "total_employer_cost"},
      {label: "Multiple of the home pay", key: "multiple_home_pay"},
    ],
  },
];

export default function CostTab() {
    const [baseSalary, setBaseSalary] = useState("150000");
    const [bonus, setBonus] = useState("20000");
    const [rate, setRate] = useState("1.10");
    const [years, setYears] = useState("2");
    
    const [result, setResult] = useState(null);
    const [error, setError] = useState("");

    async function calculate() {
        const params = new URLSearchParams({
          base_salary: baseSalary,
          bonus: bonus,
          rate: rate,
          years: years,
        }).toString()
        console.log(params)
    
        try{
          const response = await fetch("/api/cost-table/?" + params)
          const body = await response.json()
    
          if  (!response.ok) {
            setError(body.error)
            setResult(null)
          } else {
            setResult(body)
            setError("")
          }
        } catch {
          setError("Can not reach the server")
        }
      }  
      return (
        <main>
          <div>
            <label>Base salary (CHF)</label>
            <input value={baseSalary} onChange={(event) => setBaseSalary(event.target.value)}/>
          </div>
    
          <div>
            <label>Bonus</label>
            <input value={bonus} onChange={(event) => setBonus(event.target.value)}/>
           </div>
    
          <div>
            <label>Rate</label>
            <input value={rate} onChange={(event) => setRate(event.target.value)}/>
          </div>
          
           <div>
            <label>Years</label>
            <input value={years} onChange={(event) => setYears(event.target.value)}/>
          </div>
    
          <button onClick={calculate}>Calculate</button>
          {error && <p>{error}</p>}
          {result && (
      <table>
        <thead>
          <tr>
            <th></th>
            <th>Year 1</th>
            <th>Year 2</th>
            <th>Total</th>
          </tr>
        </thead>
        <tbody>
          {sections.map((section) => (
            <Fragment key={section.title}>
          <tr>
            <td colSpan={4}>{section.title}</td>
          </tr>
          {section.rows.map((row) => (
            <tr key={row.key}>
               <td>{row.label}</td>
               <td>{result.yearly_results[0][row.key]}</td>
               <td>{result.yearly_results[1][row.key]}</td>
               <td>{result.total[row.key]}</td>
            </tr>
          ))}
          </Fragment>
        ))}
        </tbody>
      </table>
    )}
    
    {result && (
      <section>
        <h2>Assumptions</h2>
        <ul>
          {result.assumptions.map((item, index) => (
            <li key={index}>
              {item.value}{" "}
              {item.source.startsWith("http")
                ? <a href={item.source} target="_blank" rel="noopener noreferrer">Source</a>
                : <span>({item.source})</span>}
            </li>
          ))}
        </ul>
      </section>
    )}
        </main>
      );
    }