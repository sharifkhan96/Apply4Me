import { useEffect, useRef, useState } from "react";
import { BriefcaseBusiness, Download, FileUp, GraduationCap, Globe2, MapPin, Plane, Save, Shirt, Trash2, UserRound } from "lucide-react";
import { api, download } from "../lib/api";
import { useApp } from "../lib/store";
import { ProgressRing } from "../components/ui";

const OCCUPATIONS = [
  ["student", "Student"], ["employed", "Employed"], ["student_employed", "Student & working"],
  ["self_employed", "Self-employed / Founder"], ["seeking", "Looking for work"], ["other", "Other"],
];

const SECTIONS = [
  { id: "identity", title: "About you", icon: UserRound, color: "#7c5cff", fields: [
    ["first_name", "First name"], ["last_name", "Last name"], ["middle_name", "Middle name"], ["preferred_name", "Preferred name", "What badges should say"],
    ["email", "Email", null, "email"], ["phone", "Phone", "+49 151 …", "tel"], ["date_of_birth", "Date of birth", null, "date"],
    ["gender", "Gender"], ["pronouns", "Pronouns", "she/her, they/them…"], ["nationality", "Nationality"],
  ] },
  { id: "location", title: "Location", icon: MapPin, color: "#ff9a5a", fields: [
    ["city", "City"], ["country", "Country"], ["address", "Street address", null, "text", true], ["postal_code", "Postal code"],
  ] },
  { id: "work", title: "Work", icon: BriefcaseBusiness, color: "#2fb8a6", fields: [
    ["occupation_status", "Current status", null, "occupation", true], ["job_title", "Job title"], ["company", "Company"],
    ["industry", "Industry"], ["years_experience", "Years of experience", null, "number"],
  ] },
  { id: "education", title: "Education", icon: GraduationCap, color: "#4f7cff", fields: [
    ["university", "University / school", null, "text", true], ["degree", "Degree", "BSc, MSc, PhD…"], ["field_of_study", "Field of study"],
    ["study_year", "Year of study", "e.g. 2"], ["graduation_year", "Graduation year", "2027", "number"], ["student_id", "Student ID"],
  ] },
  { id: "online", title: "Online & bio", icon: Globe2, color: "#e0559b", fields: [
    ["linkedin_url", "LinkedIn", "https://linkedin.com/in/…", "url"], ["github_url", "GitHub", "https://github.com/…", "url"],
    ["website_url", "Website / portfolio", "https://…", "url"], ["twitter_handle", "X / Twitter", "@handle"],
    ["bio", "Short bio", "Two or three sentences. Used for “tell us about yourself”.", "textarea", true],
  ] },
  { id: "logistics", title: "Event logistics", icon: Shirt, color: "#f5b83d", fields: [
    ["dietary_restrictions", "Dietary restrictions", "Vegetarian, no nuts…"], ["tshirt_size", "T-shirt size", null, "tshirt"],
    ["accessibility_needs", "Accessibility needs", null, "text", true],
    ["emergency_contact_name", "Emergency contact name"], ["emergency_contact_phone", "Emergency contact phone", null, "tel"],
  ] },
  { id: "travel", title: "Travel documents", icon: Plane, color: "#3e63dd", fields: [
    ["title", "Title", null, "salutation"], ["seat_preference", "Seat preference", null, "seat"],
    ["passport_number", "Passport / ID number", "Used only to fill booking forms"], ["passport_expiry", "Passport expiry", null, "date"],
    ["passport_country", "Issuing country"], ["frequent_flyer", "Frequent-flyer numbers", "BA 12345678, LH 992000…"],
    ["railcard", "Railcard", "16-25, 26-30, Two Together…"], ["railcard_number", "Railcard number"],
  ] },
];
const NULLABLE = new Set(["date_of_birth", "years_experience", "graduation_year", "passport_expiry"]);

export default function Profile() {
  const { profile, setProfile, toast } = useApp();
  const [form, setForm] = useState(null);
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [active, setActive] = useState("identity");
  const [drag, setDrag] = useState(false);
  const fileRef = useRef(null);

  useEffect(() => { if (profile && !dirty) setForm(profile); }, [profile, dirty]);

  useEffect(() => {
    const obs = new IntersectionObserver((entries) => {
      const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
      if (visible) setActive(visible.target.id);
    }, { rootMargin: "-90px 0px -60% 0px" });
    document.querySelectorAll(".form-section").forEach((el) => obs.observe(el));
    return () => obs.disconnect();
  }, [form === null]);

  if (!form) return <main className="page"><div className="skeleton" style={{ height: 500, marginTop: 20 }} /></main>;

  const set = (k, v) => { setForm((f) => ({ ...f, [k]: v })); setDirty(true); };

  async function save() {
    setSaving(true);
    try {
      const body = {};
      for (const s of SECTIONS) for (const [k] of s.fields) body[k] = NULLABLE.has(k) && form[k] === "" ? null : form[k];
      const res = await api("/profile/", { method: "PATCH", body });
      setProfile(res); setForm(res); setDirty(false);
      toast("Profile saved ✓");
    } catch (e) { toast(e.message, "error"); } finally { setSaving(false); }
  }

  async function uploadCv(file) {
    if (!file) return;
    const fd = new FormData();
    fd.append("cv", file);
    try {
      const res = await api("/profile/", { method: "PATCH", form: fd });
      setProfile(res); setForm((f) => ({ ...f, cv_name: res.cv_name, completeness: res.completeness }));
      toast("CV uploaded ✓");
    } catch (e) { toast(e.message, "error"); }
  }

  async function removeCv() {
    const res = await api("/profile/", { method: "PATCH", body: { clear_cv: true } });
    setProfile(res); setForm((f) => ({ ...f, cv_name: null, completeness: res.completeness }));
  }

  function renderInput([key, label, placeholder, type = "text"]) {
    const value = form[key] ?? "";
    if (type === "textarea") return <textarea className="textarea" value={value} placeholder={placeholder || ""} onChange={(e) => set(key, e.target.value)} />;
    if (type === "occupation") {
      return (
        <div className="choices">
          {OCCUPATIONS.map(([v, l]) => (
            <label key={v} className={`choice ${value === v ? "on" : ""}`}>
              <input type="radio" name="occupation" checked={value === v} onChange={() => set(key, v)} />{l}
            </label>
          ))}
        </div>
      );
    }
    if (type === "salutation" || type === "seat") {
      const opts = type === "seat" ? ["Window", "Aisle", "No preference"] : ["Mr", "Ms", "Mrs", "Miss", "Mx", "Dr"];
      return (
        <select className="select" value={value} onChange={(e) => set(key, e.target.value)}>
          <option value="">—</option>{opts.map((o) => <option key={o}>{o}</option>)}
        </select>
      );
    }
    if (type === "tshirt") {
      return (
        <select className="select" value={value} onChange={(e) => set(key, e.target.value)}>
          <option value="">—</option>{["XS", "S", "M", "L", "XL", "XXL"].map((s) => <option key={s}>{s}</option>)}
        </select>
      );
    }
    return <input className="input" type={type} value={value} placeholder={placeholder || ""} onChange={(e) => set(key, e.target.value)} />;
  }

  return (
    <main className="page">
      <div className="row fade-in" style={{ margin: "12px 0 32px", gap: 20 }}>
        <div style={{ flex: 1 }}>
          <div className="eyebrow">Fill it once</div>
          <h1 className="display" style={{ fontSize: 52 }}>Your <em>profile</em></h1>
          <p className="soft" style={{ margin: "8px 0 0" }}>Everything Apply4Me uses to fill forms for you. It stays private and never leaves your server.</p>
        </div>
        <ProgressRing value={form.completeness} size={84} stroke={7} />
      </div>

      <div className="profile-layout">
        <nav className="side-nav">
          {[...SECTIONS, { id: "cv", title: "CV / Resume", icon: FileUp }].map((s) => (
            <a key={s.id} href={`#${s.id}`} className={active === s.id ? "on" : ""}><s.icon size={16} />{s.title}</a>
          ))}
        </nav>

        <div>
          {SECTIONS.map((s) => (
            <section key={s.id} id={s.id} className="card pad form-section fade-in">
              <div className="section-title">
                <div className="icon-box" style={{ background: s.color }}><s.icon size={18} /></div>
                <div className="h2" style={{ fontSize: 26 }}>{s.title}</div>
              </div>
              <div className="form-grid">
                {s.fields.map((f) => (
                  <div key={f[0]} className={`field ${f[4] ? "full" : ""}`}>
                    <label>{f[1]}</label>
                    {renderInput(f)}
                  </div>
                ))}
              </div>
            </section>
          ))}

          <section id="cv" className="card pad form-section fade-in">
            <div className="section-title">
              <div className="icon-box" style={{ background: "linear-gradient(135deg,#7c5cff,#e0559b)" }}><FileUp size={18} /></div>
              <div className="h2" style={{ fontSize: 26 }}>CV / Resume</div>
            </div>
            <input ref={fileRef} type="file" hidden accept=".pdf,.doc,.docx,.odt,.rtf,.txt" onChange={(e) => uploadCv(e.target.files[0])} />
            <div className={`dropzone ${drag ? "drag" : ""}`} onClick={() => fileRef.current.click()}
              onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); uploadCv(e.dataTransfer.files[0]); }}>
              <div className="file-icon">{form.cv_name ? form.cv_name.split(".").pop().toUpperCase().slice(0, 4) : <FileUp size={20} />}</div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div className="h3" style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{form.cv_name || "Drop your CV here"}</div>
                <div className="small muted">{form.cv_name ? "Attached automatically when a form asks for a CV or resume." : "PDF, Word or ODT, up to 8 MB. Click to browse."}</div>
              </div>
              {form.cv_name && (
                <div className="row" onClick={(e) => e.stopPropagation()}>
                  <button className="btn btn-soft btn-sm btn-icon" title="Download" onClick={() => download("/profile/cv/", form.cv_name)}><Download size={15} /></button>
                  <button className="btn btn-danger btn-sm btn-icon" title="Remove" onClick={removeCv}><Trash2 size={15} /></button>
                </div>
              )}
            </div>
          </section>
        </div>
      </div>

      {dirty && (
        <div className="sticky-bar fade-in" style={{ maxWidth: 560, margin: "20px auto 0" }}>
          <span className="small soft" style={{ flex: 1 }}>You have unsaved changes</span>
          <button className="btn btn-ghost btn-sm" onClick={() => { setForm(profile); setDirty(false); }}>Discard</button>
          <button className="btn btn-primary" onClick={save} disabled={saving}>{saving ? <span className="spinner" /> : <Save size={16} />}Save profile</button>
        </div>
      )}
    </main>
  );
}
