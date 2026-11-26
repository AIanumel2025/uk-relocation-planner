"use client"
import { useState } from "react";

export default function ImmigrationTab() {
    const [months, setMonths] = useState("24");
    const [sponsorSize, setSponsorSize] = useState("large");
    const [licenceNeeded, setLicenceNeeded] = useState("true");
        
    const [result, setResult] = useState(null);
    const [error, setError] = useState("");
    
    async function calculate() {
        const params = new URLSearchParams({
              months: months,
              sponsor_size: sponsorSize,
              licence_needed: licenceNeeded,
            }).toString()
            console.log(params)

    try{
          const response = await fetch("/api/immigration-table/?" + params)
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
              <div>
                <div>
                  <label>Months</label>
                  <input value={months} onChange={(event) => setMonths(event.target.value)}/>
                </div>
          
                <div>
                  <label>Sponsor size</label>
                  <select value={sponsorSize} onChange={(event) => setSponsorSize(event.target.value)}>
                    <option value="small">Small</option>
                    <option value="large">Large</option>
                  </select>
                 </div>
          
                <div>
                  <label>Licence needed </label>
                  <select value={licenceNeeded} onChange={(event) => setLicenceNeeded(event.target.value)}>
                    <option value="false">No</option>
                    <option value="true">Yes</option>
                  </select>
                </div>
          
                <button onClick={calculate}>Calculate</button>
                {error && <p>{error}</p>}
                {result && (
                    <div>
                        <table>
                            <thead>
                                <tr>
                                  <th>Cost</th>
                                  <th>Paid by</th>
                                  <th>Amount (£)</th>
                                  <th>Source</th>
                                </tr>
                            </thead>
                            <tbody>
                                {result.lines.map((line, index) => (<tr key={index}>
                                    <td>{line.name}</td>
                                    <td>{line.payer}</td>
                                    <td>{line.amount}</td>
                                    <td><a href={line.source} target="_blank" rel="noopener noreferrer">Source</a></td>
                                    </tr>
                                ))} 
                            </tbody>
                            <tfoot>
                                <tr>
                                <td colSpan={2}>Employee total</td>
                                <td>{result.totals.employee}</td>
                                </tr>
                                <tr>
                                <td colSpan={2}>Employer total</td>
                                <td>{result.totals.employer}</td>
                                </tr>
                                <tr>
                                <td colSpan={2}>Total</td>
                                <td>{result.totals.total}</td>
                                </tr>
                            </tfoot>
                            </table>
                            </div>
            )
                }
                </div>
                );
            }