import { BrowserRouter, Routes, Route } from "react-router-dom";
import Home from "G:/intelligence document/frontend/src/pages/Home";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
