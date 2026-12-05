import { BrowserRouter, Routes, Route } from "react-router-dom";
import Properties from "./pages/owner/Properties";
import Home from "./pages/Home/Home";
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import OwnerLayout from "./layout/OwnerLayout";
import Dashboard from "./pages/owner/Dashboard";
import ProtectedRoute from "./components/ProtectedRoute";
import PropertyDetails from "./pages/owner/PropertyDetails";
import RoomsBeds from "./pages/owner/RoomsBeds";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/owner" element={<ProtectedRoute allowedRoles={["OWNER"]}><OwnerLayout /></ProtectedRoute>}>
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="properties" element={<Properties />} />
          <Route path="properties/:id" element={<PropertyDetails />} />
          <Route path="rooms" element={<RoomsBeds />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
