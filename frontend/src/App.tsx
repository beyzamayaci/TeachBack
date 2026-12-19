import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Landing from "./pages/Landing";
import { Login, Signup } from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import Courses from "./pages/Courses";
import CourseDetail from "./pages/CourseDetail";
import Assistant from "./pages/Assistant";
import TeachbackHome from "./pages/TeachbackHome";
import Session from "./pages/Session";
import Feedback from "./pages/Feedback";
import Community from "./pages/Community";
import Path from "./pages/Path";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route element={<Layout />}>
        <Route path="/app" element={<Dashboard />} />
        <Route path="/courses" element={<Courses />} />
        <Route path="/courses/:id" element={<CourseDetail />} />
        <Route path="/assistant" element={<Assistant />} />
        <Route path="/teachback" element={<TeachbackHome />} />
        <Route path="/teachback/:id" element={<Session />} />
        <Route path="/teachback/:id/feedback" element={<Feedback />} />
        <Route path="/path" element={<Path />} />
        <Route path="/community" element={<Community />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
