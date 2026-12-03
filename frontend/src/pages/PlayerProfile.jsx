
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../api/axios";

const calculateAge = dob => {
  if (!dob) return "—";
  const birth = new Date(dob);
  const today = new Date();
  let age = today.getFullYear() - birth.getFullYear();
  if (today.getMonth() < birth.getMonth() ||
      (today.getMonth() === birth.getMonth() && today.getDate() < birth.getDate())) age--;
  return age;
};

export default function PlayerProfile() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [player, setPlayer] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get(`players/${id}/`)
      .then(res => setPlayer(res.data))
      .catch(err => setError(err.response?.data?.detail || "Could not load player profile."))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <p>Loading player profile...</p>;
  if (error) return <section><p className="error">{error}</p><button onClick={() => navigate("/players")}>Back to Players</button></section>;
  if (!player) return null;

  const details = [
    ["Full Name", player.full_name],
    ["Preferred Name", player.preferred_name || "—"],
    ["Gender", player.gender === "M" ? "Male" : player.gender === "F" ? "Female" : "—"],
    ["Date of Birth", player.date_of_birth || "—"],
    ["Age", calculateAge(player.date_of_birth)],
    ["Nationality", player.nationality_name || "—"],
    ["Preferred Foot", player.preferred_foot || "—"],
    ["Jersey Name", player.jersey_name || "—"],
    ["Height", player.current_height_cm ? `${player.current_height_cm} cm` : "—"],
    ["Weight", player.current_weight_kg ? `${player.current_weight_kg} kg` : "—"],
    ["Position", player.position_name || "—"],
    ["Organization", player.organization_name || "—"],
    ["Team", player.team_name || "—"],
    ["Season", player.season_name || "—"],
    ["Squad Number", player.squad_number_display ?? "—"],
    ["Registration Type", player.registration_type_display || "—"],
    ["Registration Start", player.registration_start_date || "—"],
    ["Registration End", player.registration_end_date || "—"]
  ];

  return (
    <section className="player-profile">
      <button type="button" onClick={() => navigate("/players")}>← Back to Players</button>

      <div className="profile-header">
        {player.person_photo
          ? <img src={player.person_photo} alt={player.full_name} className="profile-photo" />
          : <div className="profile-photo-placeholder">No Photo</div>}
        <div>
          <h1>{player.full_name}</h1>
          <p>{player.position_name || "Player"} · {player.team_name || "No current team"}</p>
          <p>{player.nationality_name || ""}</p>
        </div>
      </div>

      <div className="profile-details">
        <h2>Player Information</h2>
        <div className="profile-grid">
          {details.map(([label, value]) => (
            <div className="profile-item" key={label}>
              <span>{label}</span>
              <strong>{value}</strong>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
