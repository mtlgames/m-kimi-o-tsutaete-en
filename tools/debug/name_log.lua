-- Log the player's name fields (800C2FD0 surname, +0xA given name) every 100 frames.
local ffi = require("ffi")
L.on_frame(function(n)
  if n % 100 ~= 0 then return end
  local m = PCSX.getMemPtr()
  L.log("NAME [" .. ffi.string(m + 0xC2FD0) .. "] [" .. ffi.string(m + 0xC2FDA) .. "]")
end)
