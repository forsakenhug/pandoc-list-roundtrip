-- Preserve noninitial nested ordered lists behind one HTML container.
if FORMAT ~= 'markdown' then return {} end

local function has_offset_nested_list(list)
  local found = false
  for _, item in ipairs(list.content) do
    pandoc.Pandoc(item):walk({
      OrderedList = function(nested)
        if nested.start ~= 1 then found = true end
      end
    })
    if found then return true end
  end
  return false
end

local function preserve(list)
  if has_offset_nested_list(list) then
    local html = pandoc.write(pandoc.Pandoc({list}), 'html5')
    return pandoc.RawBlock('html', html), false
  end
end

return {{traverse = 'topdown', OrderedList = preserve, BulletList = preserve}}
