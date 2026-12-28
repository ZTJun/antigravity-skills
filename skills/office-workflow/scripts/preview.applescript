on run argv
    set src to item 1 of argv
    set docName to item 2 of argv
    set dest to item 3 of argv
    tell application id "com.microsoft.Word"
        with timeout of 90 seconds
            open file name src read only true add to recent files false
            repeat 50 times
                if exists document docName then exit repeat
                delay 0.1
            end repeat
            if not (exists document docName) then error "Wrong document or repair dialog"
            set d to document docName
            if (POSIX path of (full name of d as text)) is not src then error "Wrong document path"
            try
                if not (saved of d) then error "Unexpected unsaved changes"
                save as d file name dest file format format PDF
            on error errText number errNumber
                my closeVerified(docName, src)
                error errText number errNumber
            end try
            my closeVerified(docName, src)
        end timeout
    end tell
end run

on closeVerified(docName, src)
    tell application id "com.microsoft.Word"
        if exists document docName then
            set d to document docName
            if (POSIX path of (full name of d as text)) is src and (saved of d) then close d saving no
        end if
    end tell
end closeVerified
