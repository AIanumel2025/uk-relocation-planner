"use client"
import { useState } from "react";

const requirements = [{
    title: "Work permit",
    points: [
      {text: "Senior or specialist worker visa applied from outside the UK.", 
        source: "https://www.gov.uk/senior-specialist-worker-visa"},
      {text: "Will need a Certificate of sponsorship (CoS), with at least £52500 pay, an eligible occupation, and 12 months with the employer outside the UK if paid under £73,900.", 
        source: "https://www.gov.uk/senior-specialist-worker-visa/eligibility"},
    ],
  },
  {title: "Business visit", 
    points: [
        {text: "Swiss citizen needs an ETA for visits up to 6months. £20, valid for 2 years. Business activities are allowed on ETA, but working on the assignment is prohibited.", 
        source: "https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen"},
    ] },
  {title: "Passport", 
    points: [
        {text: "Valid passport or other document showing identity and nationality for the visa application.", 
        source: "https://www.gov.uk/senior-specialist-worker-visa/documents-you-need-to-apply"},
        {text: "Valid passport to enter the UK. The ETA must be used with the same passport", 
        source: "https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen"}

    ] },
  {title: "What the company must do", 
    points: [
        {text: "UK subsidiary holds a worker sponsor licence, assigns the cos and pays the sponsor fees and skills charge. It cannot be passed to the employee", 
        source: "https://www.gov.uk/government/publications/sponsor-a-global-business-mobility-worker"},
        {text: "Swiss employer applies for a certificate of coverage to keep the employee in Swiss social security.", 
        source: "https://www.bsv.admin.ch/de/entsandte"}
    ] },
  { title: "Time", 
    points: [
        {text: "Apply up to 3 months before the job start date, because a decision takes about 3 weeks from outside the UK.", 
        source: "https://www.gov.uk/senior-specialist-worker-visa"}
    ]},
];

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
                {requirements.map((item) => (<section key={item.title}>
                            <h3>{item.title}</h3>
                            <ul style={{ paddingLeft: "1.5rem" }}>
                            {item.points.map((point, index) => (
                            <li key={index}>
                                {point.text}{" "}
                                <a href={point.source} target="_blank" rel="noopener noreferrer">Source</a>
                            </li>
                            ))}
                        </ul>
                    </section>
                ))}

                </div>
                );
            }