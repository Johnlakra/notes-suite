import "../index";
import { startBridge } from "../bridge";

const root = document.getElementById("root");
if (root) startBridge(root);
