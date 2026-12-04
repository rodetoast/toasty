local sprite = app.activeSprite
assert(sprite, "No sprite to inspect")
for _, tag in ipairs(sprite.tags) do
  print(tag.name .. ":" .. tag.repeats)
end
